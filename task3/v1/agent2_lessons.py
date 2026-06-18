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
        f"Read the file {article_path} (using the Read tool) — it contains JSON with the article's "
        "title and text fields.\n"
        "Turn the article's text into several short mini-lessons for employee training.\n"
        "Rules:\n"
        "- each mini-lesson is a self-contained chunk that takes 1-3 minutes to read;\n"
        "- no more than 200-300 words per lesson;\n"
        "- keep the key facts and terms from the original, do not invent anything;\n"
        "- give each lesson a short title.\n"
        "Return the list of lessons."
    )


def split_lessons(article_path: str, *, timeout: int = 300) -> dict:
    return run_claude(
        _prompt_lessons(article_path),
        label="Агент 2",
        allowed_tools="Read",
        schema=SCHEMA_LESSONS,
        timeout=timeout,
    )


if __name__ == "__main__":
    import tempfile

    from agent1_extractor import extract_article

    url = "https://support.claude.com/en/articles/9015913-how-to-get-support"
    article = extract_article(url, timeout=90)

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