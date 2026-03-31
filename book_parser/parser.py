"""Функции для загрузки HTML, диагностики и парсинга карточек книг."""

from __future__ import annotations

import logging
from typing import Any

import requests
from bs4 import BeautifulSoup, Tag

from config import BASE_DOMAIN, HEADERS, TIMEOUT
from utils import make_absolute_url, normalize_price, safe_get_attr, safe_get_text

logger = logging.getLogger(__name__)

# Все селекторы собраны в одном месте, чтобы их было легко заменить.
# Сначала идут более точные варианты, потом более общие запасные.
BOOK_CARD_STRATEGIES = [
    {
        "name": "Точные карточки каталога",
        "selectors": [
            "article[data-testid='product-card']",
            "div[data-testid='product-card']",
            "div[data-chg-product-card]",
            "article.product-card",
            "div.product-card",
        ],
    },
    {
        "name": "Ссылки на товар внутри контейнеров",
        "selectors": [
            "article:has(a[href*='/product/'])",
            "div:has(a[href*='/product/'])",
            "li:has(a[href*='/product/'])",
        ],
    },
    {
        "name": "Общие карточки с упоминанием product",
        "selectors": [
            "article[class*='product']",
            "div[class*='product']",
            "div[class*='card']",
            "li[class*='product']",
        ],
    },
]

BOOK_FIELD_SELECTORS = {
    "title": [
        "a[href*='/product/'][title]",
        "a[title]",
        "[data-testid='product-title']",
        "[itemprop='name']",
        "[class*='title']",
        "h3",
        "h2",
    ],
    "author": [
        ".product-card__subtitle",
        "[data-testid='product-author']",
        "[itemprop='author']",
        "[class*='author']",
        "p[class*='author']",
        "span[class*='author']",
    ],
    "price_current": [
        ".product-mini-card-price__price",
        "[data-testid='current-price']",
        "[class*='current-price']",
        "[class*='final-price']",
        "[itemprop='price']",
        "[class*='price-current']",
    ],
    "price_old": [
        ".product-mini-card-price__old-price",
        "[data-testid='old-price']",
        "[class*='old-price']",
        "[class*='previous-price']",
        "s[class*='price']",
        "[class*='discount'] s",
    ],
    "url": [
        "a[href*='/product/']",
        "a[href]",
    ],
}

DIAGNOSTIC_SELECTORS = {
    "potential_cards": [
        "article",
        "div.product-card",
        "div[data-testid='product-card']",
        "div[data-chg-product-card]",
        "li",
    ],
    "product_links": [
        "a[href*='/product/']",
        "a[href*='/catalog/books/']",
    ],
    "json_signs": [
        "script[type='application/ld+json']",
        "script#__NEXT_DATA__",
    ],
}


def get_html(url: str) -> str | None:
    """Загружает HTML страницы и возвращает его строкой."""
    logger.info("Запрос страницы: %s", url)

    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()
    except requests.RequestException as error:
        logger.error("Не удалось загрузить страницу: %s", error)
        return None

    logger.info(
        "Страница успешно загружена: status_code=%s, html_length=%s",
        response.status_code,
        len(response.text),
    )
    return response.text


def inspect_html(html: str) -> dict[str, Any]:
    """Делает грубую диагностику HTML перед основным парсингом."""
    soup = BeautifulSoup(html, "lxml")

    potential_card_count = _count_by_selectors(soup, DIAGNOSTIC_SELECTORS["potential_cards"])
    product_link_count = _count_by_selectors(soup, DIAGNOSTIC_SELECTORS["product_links"])
    json_script_count = _count_by_selectors(soup, DIAGNOSTIC_SELECTORS["json_signs"])

    next_data_found = "__NEXT_DATA__" in html
    ld_json_found = "application/ld+json" in html

    return {
        "html_length": len(html),
        "has_potential_cards": potential_card_count > 0,
        "potential_card_count": potential_card_count,
        "has_product_links": product_link_count > 0,
        "product_link_count": product_link_count,
        "has_json_signs": json_script_count > 0 or next_data_found or ld_json_found,
        "json_script_count": json_script_count,
        "has_next_data": next_data_found,
        "has_ld_json": ld_json_found,
    }


def parse_books(html: str) -> list[dict]:
    """Извлекает данные о книгах из HTML страницы каталога."""
    soup = BeautifulSoup(html, "lxml")
    cards = _find_book_cards(soup)

    if not cards:
        logger.warning("Карточки книг не найдены. Проверьте селекторы в parser.py")
        return []

    logger.info("Найдено карточек: %s", len(cards))

    books: list[dict] = []
    seen_urls: set[str] = set()

    for card in cards:
        try:
            book = {
                "title": _extract_text_by_selectors(card, BOOK_FIELD_SELECTORS["title"]),
                "author": _extract_text_by_selectors(card, BOOK_FIELD_SELECTORS["author"]),
                "price_current": normalize_price(
                    _extract_text_by_selectors(card, BOOK_FIELD_SELECTORS["price_current"])
                ),
                "price_old": normalize_price(
                    _extract_text_by_selectors(card, BOOK_FIELD_SELECTORS["price_old"])
                ),
                "url": _extract_url(card),
            }
        except Exception as error:
            logger.warning("Не удалось обработать одну из карточек: %s", error)
            continue

        if not book["title"] and not book["url"]:
            logger.warning("Пропущена пустая карточка без title и url")
            continue

        if book["url"] and book["url"] in seen_urls:
            logger.info("Пропущен дубликат карточки по url: %s", book["url"])
            continue

        if book["url"]:
            seen_urls.add(book["url"])

        books.append(book)

    return books


def _find_book_cards(soup: BeautifulSoup) -> list[Tag]:
    """Ищет карточки книг по нескольким стратегиям поиска."""
    for strategy in BOOK_CARD_STRATEGIES:
        strategy_name = strategy["name"]
        for selector in strategy["selectors"]:
            cards = soup.select(selector)
            filtered_cards = [card for card in cards if _looks_like_book_card(card)]
            if filtered_cards:
                logger.info(
                    "Карточки найдены. Стратегия: %s, селектор: %s, количество: %s",
                    strategy_name,
                    selector,
                    len(filtered_cards),
                )
                return filtered_cards
    return []


def _looks_like_book_card(card: Tag) -> bool:
    """Проверяет, похож ли HTML-блок на карточку товара книги."""
    title = _extract_text_by_selectors(card, BOOK_FIELD_SELECTORS["title"])
    link = _extract_url(card)
    return bool(title or link)


def _extract_text_by_selectors(card: Tag, selectors: list[str]) -> str:
    """Ищет первый подходящий элемент и возвращает его текст."""
    for selector in selectors:
        element = card.select_one(selector)
        text = safe_get_text(element)
        if text:
            return text
    return ""


def _extract_url(card: Tag) -> str:
    """Извлекает ссылку на книгу и делает её абсолютной."""
    for selector in BOOK_FIELD_SELECTORS["url"]:
        element = card.select_one(selector)
        href = safe_get_attr(element, "href")
        if href:
            return make_absolute_url(BASE_DOMAIN, href)
    return ""


def _count_by_selectors(soup: BeautifulSoup, selectors: list[str]) -> int:
    """Подсчитывает количество найденных элементов по набору селекторов."""
    unique_elements: set[int] = set()
    for selector in selectors:
        for element in soup.select(selector):
            unique_elements.add(id(element))
    return len(unique_elements)

