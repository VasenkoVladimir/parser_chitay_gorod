"""Вспомогательные функции для безопасного извлечения данных."""

from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import Tag


def safe_get_text(element: Tag | None) -> str:
    """Возвращает текст элемента или пустую строку, если элемента нет."""
    if element is None:
        return ""
    return element.get_text(strip=True)


def safe_get_attr(element: Tag | None, attr: str) -> str:
    """Безопасно возвращает значение атрибута или пустую строку."""
    if element is None:
        return ""
    value = element.get(attr, "")
    return value.strip() if isinstance(value, str) else ""


def make_absolute_url(base_domain: str, url: str) -> str:
    """Преобразует относительную ссылку в абсолютную."""
    if not url:
        return ""
    return urljoin(base_domain, url)


def normalize_price(raw: str) -> str:
    """Оставляет в цене только цифры и возвращает пустую строку, если цифр нет."""
    if not raw:
        return ""

    cleaned = raw.replace("\xa0", " ").replace("₽", " ").replace("руб.", " ")
    digits_only = re.sub(r"\D+", "", cleaned)
    return digits_only
