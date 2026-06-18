import datetime
import json
import os
import re
import tempfile

from agent1_extractor import extract_article
from agent2_lessons import split_lessons
from agent3_personalizer import build_recommendations
from claude_client import AgentError

OUTPUT_DIR = "outputs"
DEFAULT_USERS_FILE = "users.md"


def parse_users(path: str) -> list[dict]:
    """
    Простой разбор users.md (YAML-список с полями name/role/context).
    Делаем это отдельно от Агента 3, чтобы порядок и полнота итогового
    списка гарантировались кодом, а не зависели от того, что вернёт модель.
    """
    users = []
    current = None
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            stripped = raw_line.strip()
            if not stripped:
                continue
            if stripped.startswith("- "):
                if current:
                    users.append(current)
                current = {}
                stripped = stripped[2:]
            if ":" in stripped and current is not None:
                key, _, value = stripped.partition(":")
                current[key.strip()] = value.strip()
    if current:
        users.append(current)
    return users


def merge_recommendations(users: list[dict], recommendations: list[dict]) -> list[tuple[str, str]]:
    """
    Сопоставляет пользователей из users.md с рекомендациями агента 3, сохраняя
    порядок исходного файла. Для тех, кому ничего не подошло, ставит '—'.
    Единая точка сборки — её используют и печать в консоль, и запись в файл.
    """
    rec_by_name = {rec["name"].strip(): rec["message"] for rec in recommendations}
    return [
        (user.get("name", "—"), rec_by_name.get(user.get("name", "—"), "—"))
        for user in users
    ]


def slugify(text: str, max_len: int = 40) -> str:
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE).strip().lower()
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:max_len] or "lesson"


def save_recommendations(
    article_title: str,
    article_text: str,
    url: str,
    lessons: list[dict],
    ordered_recs: list[tuple[str, str]],
) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    filename = f"{timestamp}_{slugify(article_title)}.md"
    path = os.path.join(OUTPUT_DIR, filename)

    lines = [
        f"# Рекомендации по обучению: {article_title}",
        "",
        f"- Источник: {url}",
        f"- Сгенерировано: {datetime.datetime.now().isoformat(timespec='seconds')}",
        f"- Мини-уроков в материале: {len(lessons)}",
        "",
        "## Кому отправить",
        "",
    ]

    for name, message in ordered_recs:
        lines.append(f"- **{name}**: {message}")

    lines += ["", "## Мини-уроки", ""]
    for i, lesson in enumerate(lessons, start=1):
        lines.append(f"### {i}. {lesson['title']}")
        lines.append("")
        lines.append(lesson["content"])
        lines.append("")

    lines += ["## Исходный текст статьи", "", article_text]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    return path


def process_url(url: str, users_path: str) -> str:
    users = parse_users(users_path)

    with tempfile.TemporaryDirectory(prefix="pipeline_") as run_dir:
        article = extract_article(url)

        article_path = os.path.join(run_dir, "article.json")
        with open(article_path, "w", encoding="utf-8") as f:
            json.dump(article, f, ensure_ascii=False)

        lessons_data = split_lessons(article_path)

        lessons_path = os.path.join(run_dir, "lessons.json")
        with open(lessons_path, "w", encoding="utf-8") as f:
            json.dump(lessons_data, f, ensure_ascii=False)

        recs_data = build_recommendations(lessons_path, users_path)
        ordered_recs = merge_recommendations(users, recs_data["recommendations"])

        print("\nКому отправить:")
        for name, message in ordered_recs:
            print(f"  - {name}: {message}")

        result_path = save_recommendations(
            article["title"], article["text"], url, lessons_data["lessons"], ordered_recs
        )
        return result_path


def main() -> None:
    users_path = os.environ.get("USERS_FILE", DEFAULT_USERS_FILE)

    if not os.path.exists(users_path):
        print(f"Не найден файл с пользователями: {users_path}")
        return

    print("Готов принимать URL (Ctrl+C для выхода).")

    while True:
        try:
            url = input("\nURL: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nЗавершение.")
            break

        if not url:
            continue

        try:
            result_path = process_url(url, users_path)
            print(f"\n  Готово: {result_path}")
        except AgentError as exc:
            print(f"  Ошибка агента: {exc}")
        except Exception as exc:
            print(f"  Неожиданная ошибка: {exc}")


if __name__ == "__main__":
    main()