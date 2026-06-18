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
        f"Read the file with mini-lessons {lessons_path} (JSON with a lessons field) and the file "
        f"with users {users_path} — both using the Read tool.\n"
        "The users file is a YAML list; each item has fields name, role, and context (context "
        "describes the person's interests and work context).\n"
        "For each user, assess how much the lesson topics overlap with their interests from the "
        "context field (and role).\n"
        "If there is a genuine overlap, write one short personal message inviting them to check out "
        "the training.\n"
        "Tone and style for the message:\n"
        "- write like a quick, warm nudge from a colleague, not corporate copy;\n"
        "- one short sentence, ideally under 20 words;\n"
        "- no em dashes, no semicolons, no generic AI-sounding phrases (e.g. 'in today's "
        "fast-paced world', 'it's worth noting', 'dive into', 'unlock', 'game-changer', "
        "'delve into', 'leverage');\n"
        "- sound like something a real person would actually type to a coworker, not a press "
        "release.\n"
        "If there is no overlap at all, do not include that user in the response at all.\n"
        "Return the list of recommendations only for those who genuinely should receive a message."
    )


def build_recommendations(lessons_path: str, users_path: str, *, timeout: int = 300) -> dict:
    return run_claude(
        _prompt_recommendations(lessons_path, users_path),
        label="Агент 3",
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

    users_path = "users.md"

    recs = build_recommendations(lessons_path, users_path, timeout=90)
    print(f"Рекомендаций: {len(recs['recommendations'])}")
    for rec in recs["recommendations"]:
        print("—", rec["name"], ":", rec["message"])