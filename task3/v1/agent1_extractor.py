from claude_client import run_claude

SCHEMA_EXTRACT = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "text": {"type": "string"},
    },
    "required": ["title", "text"],
}


def _prompt_extract(url: str) -> str:
    return (
        f"Открой страницу по адресу {url} с помощью инструмента WebFetch и извлеки из неё "
        "основную статью.\n"
        "Убери навигацию, меню, рекламу, блоки 'похожие статьи', комментарии и подписи "
        "к баннерам — оставь только содержательный текст самой статьи.\n"
        "Не сокращай и не пересказывай — верни текст полностью, в виде чистого читаемого "
        "текста без HTML-тегов и мусора разметки (подзаголовки можно оставить как обычный "
        "текст).\n"
        "Верни заголовок статьи и сам текст."
    )


def extract_article(url: str) -> dict:
    """Возвращает {'title': str, 'text': str} для статьи по указанному URL."""
    return run_claude(_prompt_extract(url), allowed_tools="WebFetch", schema=SCHEMA_EXTRACT)


if __name__ == "__main__":
    url = "https://support.claude.com/en/articles/9015913-how-to-get-support"  # замените на свою статью
    article = extract_article(url)
    print("Заголовок:", article["title"])
    print("Длина текста:", len(article["text"]), "символов")
    print(article["text"][:500])