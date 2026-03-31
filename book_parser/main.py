"""Точка входа в учебный парсер каталога книг."""

from __future__ import annotations

import logging

from config import BASE_URL, OUTPUT_FILE
from parser import get_html, inspect_html, parse_books
from saver import save_to_csv


def setup_logging() -> None:
    """Настраивает базовое логирование проекта."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )


def main() -> None:
    """Запускает полный цикл: загрузка, диагностика, парсинг и сохранение данных."""
    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("Старт программы")
    html = get_html(BASE_URL)

    if html is None:
        logger.error("Работа завершена: HTML страницы не получен")
        print("Сайт недоступен или страница не загрузилась.")
        return

    diagnostics = inspect_html(html)
    logger.info("Диагностика HTML: %s", diagnostics)

    books = parse_books(html)

    if not books:
        logger.warning(
            "Книги не найдены: возможно, селекторы неверны или данные грузятся не из HTML"
        )
        print(
            "Книги не найдены. Возможно, селекторы неверны или данные грузятся не из HTML."
        )
        return

    logger.info("Первые 3 записи: %s", books[:3])
    save_to_csv(books, OUTPUT_FILE)
    print(f"Готово. Сохранено книг: {len(books)}. Файл: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
