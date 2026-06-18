from claude_client import run_claude

SCHEMA_RECS = {
    "type": "object",
    "properties": {
        "recommendations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "message": {"type": "string"},
                },
                "required": ["name", "message"],
            },
        }
    },
    "required": ["recommendations"],
}


def _prompt_recommendations(lessons_path: str, users_path: str) -> str:
    return (
        f"Прочитай файл с мини-уроками {lessons_path} (JSON с полем lessons) и файл "
        f"с пользователями {users_path} — оба инструментом Read.\n"
        "Файл пользователей — это YAML-список, каждый элемент которого имеет поля name, "
        "role и context (context описывает интересы и рабочий контекст человека).\n"
        "Для каждого пользователя оцени, насколько темы уроков пересекаются с его интересами "
        "из поля context (и role).\n"
        "Если пересечение есть — придумай одно короткое (одно предложение) персональное "
        "сообщение с приглашением пройти обучение, объясняющее именно этому человеку, "
        "почему ему может быть полезно, с учётом его role и context.\n"
        "Если пересечения нет совсем — не включай этого пользователя в ответ вообще.\n"
        "Верни список рекомендаций только для тех, кому действительно стоит отправить "
        "сообщение."
    )


def build_recommendations(lessons_path: str, users_path: str, *, timeout: int = 300) -> dict:
    """Принимает путь к JSON с уроками и путь к users.md, возвращает {'recommendations': [...]}."""
    return run_claude(
        _prompt_recommendations(lessons_path, users_path),
        allowed_tools="Read",
        schema=SCHEMA_RECS,
        timeout=timeout,
    )


if __name__ == "__main__":
    import json
    import tempfile

    from agent1_extractor import extract_article
    from agent2_lessons import split_lessons

    url = "https://support.claude.com/en/articles/9015913-how-to-get-support"
    article = extract_article(url, timeout=90)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as f:
        json.dump(article, f, ensure_ascii=False)
        article_path = f.name

    lessons = split_lessons(article_path, timeout=90)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as f:
        json.dump(lessons, f, ensure_ascii=False)
        lessons_path = f.name

    users_path = "users.md"  # должен лежать в корне проекта

    recs = build_recommendations(lessons_path, users_path, timeout=90)
    print(f"Рекомендаций: {len(recs['recommendations'])}")
    for rec in recs["recommendations"]:
        print("—", rec["name"], ":", rec["message"])