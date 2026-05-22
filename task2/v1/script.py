import json
import re
import urllib.request
from pathlib import Path

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gemma4:e2b"


def call_ollama(prompt: str) -> str:
    payload = json.dumps({
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.3, "num_predict": 1024}
    }).encode()

    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read())
        print("RAW KEYS:", list(data.keys()))
        print("RAW DATA:", str(data)[:500])
        return data.get("response", "").strip()


def parse_employees(text: str) -> list[str]:
    """Разбивает employees.md на список блоков — по одному на сотрудника."""
    blocks = re.split(r"\n(?=- name:)", text.strip())
    return [b.strip() for b in blocks if b.strip() and "name:" in b]


def main():
    base = Path(__file__).parent
    employees_path = base / "employees.md"
    news_path = base / "ai_news.md"
    prompt_path = base / "prompt.md"
    output_path = base / "result.md"

    template = prompt_path.read_text(encoding="utf-8")
    news = news_path.read_text(encoding="utf-8")
    employees = parse_employees(employees_path.read_text(encoding="utf-8"))

    print(f"Сотрудников: {len(employees)}")
    print(f"Модель: {MODEL}\n")

    results = []

    for i, employee in enumerate(employees, 1):
        # Достаём имя для лога
        name_match = re.search(r"name:\s*(.+)", employee)
        name = name_match.group(1).strip() if name_match else f"#{i}"

        print(f"[{i}/{len(employees)}] {name}...", end=" ", flush=True)

        prompt = template.replace("{employee}", employee).replace("{news}", news)
        response = call_ollama(prompt)
        print("DEBUG:", repr(response[:200]))

        # Определяем решение для лога
        decision = "HOOK" if "decision: hook" in response.lower() else "SKIP"
        print(decision)

        results.append(f"<!-- {name} -->\n{response}")

    # Собираем result.md
    news_title = ""
    for line in news.splitlines():
        if line.startswith("##"):
            news_title = line.strip("# ").strip()
            break

    output = f"# Результаты\n\n**Новость:** {news_title}  \n**Сотрудников:** {len(employees)}\n\n---\n\n"
    output += "\n\n---\n\n".join(results)

    output_path.write_text(output, encoding="utf-8")
    print(f"\nГотово → {output_path}")


if __name__ == "__main__":
    main()
