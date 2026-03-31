"""Настройки проекта парсера книг."""

BASE_URL = "https://www.chitai-gorod.ru/catalog/books-18030"
BASE_DOMAIN = "https://www.chitai-gorod.ru"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
}

TIMEOUT = 15

OUTPUT_FILE = "data/books.csv"
