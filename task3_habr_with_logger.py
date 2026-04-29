import requests
from bs4 import BeautifulSoup
import time
import os
from datetime import datetime
from functools import wraps


# ── Logger decorator (parametrized) ──────────────────────────────────────────

def logger(path):
    def __logger(old_function):
        @wraps(old_function)
        def new_function(*args, **kwargs):
            result = old_function(*args, **kwargs)
            with open(path, 'a', encoding='utf-8') as log_file:
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                # Truncate potentially huge args (HTML responses) for readability
                args_repr = repr(args)[:200]
                kwargs_repr = repr(kwargs)[:200]
                log_file.write(
                    f'{timestamp} | '
                    f'function: {old_function.__name__} | '
                    f'args: {args_repr}, kwargs: {kwargs_repr} | '
                    f'return: {repr(result)[:200]}\n'
                )
            return result

        return new_function

    return __logger


# ── Constants ─────────────────────────────────────────────────────────────────

LOG_PATH = 'habr_parser.log'
KEYWORDS = ['дизайн', 'фото', 'web', 'python']
URL = 'https://habr.com/ru/all/'
HEADERS = {'User-Agent': 'Mozilla/5.0'}


# ── Logged helper functions ───────────────────────────────────────────────────

@logger(LOG_PATH)
def fetch_page(url):
    """Загружает страницу и возвращает её текст."""
    response = requests.get(url, headers=HEADERS)
    return response.text


@logger(LOG_PATH)
def parse_articles(html):
    """Парсит список статей со страницы; возвращает количество найденных."""
    soup = BeautifulSoup(html, 'html.parser')
    articles = soup.find_all('article')
    return len(articles)


@logger(LOG_PATH)
def keyword_in_text(text, keywords):
    """Проверяет наличие ключевых слов в тексте; возвращает True/False."""
    lower = text.lower()
    return any(kw.lower() in lower for kw in keywords)


@logger(LOG_PATH)
def fetch_article_text(url):
    """Загружает тело статьи; возвращает текст или пустую строку."""
    resp = requests.get(url, headers=HEADERS)
    soup = BeautifulSoup(resp.text, 'html.parser')
    body = soup.find('div', class_='tm-article-body')
    return body.text if body else ''


# ── Main parser logic ─────────────────────────────────────────────────────────

def main():
    if os.path.exists(LOG_PATH):
        os.remove(LOG_PATH)

    html = fetch_page(URL)
    soup = BeautifulSoup(html, 'html.parser')
    articles = soup.find_all('article')

    parse_articles(html)  # logged call — записывает кол-во статей

    for article in articles:
        title_tag = article.find('h2')
        if not title_tag:
            continue

        title = title_tag.text.strip()
        link = 'https://habr.com' + title_tag.find('a')['href']

        time_tag = article.find('time')
        date = time_tag['datetime'] if time_tag else 'Нет даты'

        preview = article.text

        if keyword_in_text(preview, KEYWORDS):
            print(f'{date} – {title} – {link}')
            continue

        # Идём в статью только если preview не сработал
        article_text = fetch_article_text(link)

        if keyword_in_text(article_text, KEYWORDS):
            print(f'{date} – {title} – {link}')

        time.sleep(0.2)


if __name__ == '__main__':
    main()
