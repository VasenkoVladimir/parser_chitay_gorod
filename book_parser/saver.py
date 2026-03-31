"""Сохранение данных в CSV."""

from __future__ import annotations

import csv
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

CSV_FIELDS = ["title", "author", "price_current", "price_old", "url"]
CSV_HEADERS_RU = ["Название", "Автор", "Текущая цена", "Старая цена", "Ссылка"]


def save_to_csv(data: list[dict], file_path: str) -> None:
    """Сохраняет список словарей в CSV-файл с русскими заголовками."""
    output_path = Path(file_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with output_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
            writer = csv.writer(csv_file, delimiter=";", quoting=csv.QUOTE_MINIMAL)
            writer.writerow(CSV_HEADERS_RU)

            for row in data:
                writer.writerow([
                    row.get("title", ""),
                    row.get("author", ""),
                    row.get("price_current", ""),
                    row.get("price_old", ""),
                    row.get("url", ""),
                ])
    except PermissionError:
        logger.error(
            "Не удалось сохранить CSV: файл %s открыт в другой программе. Закройте его и запустите парсер снова.",
            output_path,
        )
        return

    logger.info("Сохранено строк: %s", len(data))
    logger.info("Файл сохранён: %s", output_path)
