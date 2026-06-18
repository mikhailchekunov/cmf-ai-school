import json

from claude_client import run_claude

SCHEMA_LESSONS = {
    "type": "object",
    "properties": {
        "lessons": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["title", "content"],
            },
        }
    },
    "required": ["lessons"],
}


def _prompt_lessons(article_path: str) -> str:
    return (
        f"Прочитай файл {article_path} (инструментом Read) — в нём JSON с полями title и text "
        "статьи.\n"
        "Преобразуй текст статьи в несколько коротких мини-уроков для последующего обучения "
        "сотрудников.\n"
        "Правила:\n"
        "- каждый мини-урок — самостоятельный смысловой блок, читается за 1-3 минуты;\n"
        "- не больше 200-300 слов на урок;\n"
        "- сохраняй ключевые факты и термины из оригинала, ничего не выдумывай;\n"
        "- у каждого урока — короткий заголовок.\n"
        "Верни список уроков."
    )


def split_lessons(article_path: str, *, timeout: int = 300) -> dict:
    """Принимает путь к JSON-файлу вида {'title': .., 'text': ..} и возвращает {'lessons': [...]}."""
    return run_claude(
        _prompt_lessons(article_path), allowed_tools="Read", schema=SCHEMA_LESSONS, timeout=timeout
    )


if __name__ == "__main__":
    import tempfile

    from agent1_extractor import extract_article

    url = "https://support.claude.com/en/articles/9015913-how-to-get-support"
    article = extract_article(url, timeout=180)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as f:
        json.dump(article, f, ensure_ascii=False)
        article_path = f.name

    lessons = split_lessons(article_path, timeout=90)
    print(f"Уроков: {len(lessons['lessons'])}")
    for lesson in lessons["lessons"]:
        print("—", lesson["title"])
        print(lesson["content"][:200])
        print()