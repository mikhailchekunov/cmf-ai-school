import re
from pathlib import Path
import urllib.request
import json

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gemma4:e2b"

def call_ollama(prompt: str, max_tokens: int = 100) -> str:
    payload = json.dumps({
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.3, "num_predict": max_tokens}
    }).encode()

    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())["response"].strip()


def parse_employees(text: str) -> list[str]:
    blocks = re.split(r"\n(?=- name:)", text.strip())
    return [b.strip() for b in blocks if b.strip() and "name:" in b]


def main():
    base = Path(__file__).parent
    news             = (base / "ai_news.md").read_text(encoding="utf-8")
    employees        = parse_employees((base / "employees.md").read_text(encoding="utf-8"))
    prompt_decision  = (base / "prompt_decision.md").read_text(encoding="utf-8")
    prompt_hook      = (base / "prompt_hook.md").read_text(encoding="utf-8")
    output_path      = base / "result.md"

    print(f"Сотрудников: {len(employees)}, модель: {MODEL}\n")

    results = []

    for i, employee in enumerate(employees, 1):
        name_match = re.search(r"name:\s*(.+)", employee)
        name = name_match.group(1).strip() if name_match else f"#{i}"

        # Вызов 1 — решение
        p1 = prompt_decision.replace("{employee}", employee).replace("{news}", news)
        decision_raw = call_ollama(p1, max_tokens=10).upper()
        decision = "HOOK" if "HOOK" in decision_raw else "SKIP"

        print(f"[{i}/{len(employees)}] {name}... {decision}", end="")

        # Вызов 2 — hook только если HOOK
        hook = ""
        if decision == "HOOK":
            p2 = prompt_hook.replace("{employee}", employee).replace("{news}", news)
            hook = call_ollama(p2, max_tokens=60)

        print(f" — {hook[:60] if hook else ''}")

        results.append((name, decision, hook))

    # Собираем result.md
    news_title = next((l.lstrip("# ").strip() for l in news.splitlines() if l.startswith("#")), "Новость")

    lines = [
        f"# Результаты\n",
        f"**Новость:** {news_title}  ",
        f"**Сотрудников:** {len(employees)}\n",
        "---\n"
    ]

    for name, decision, hook in results:
        lines.append(f"### {name}")
        if decision == "HOOK":
            lines.append(f"**decision:** hook  ")
            lines.append(f"**hook:** {hook}")
        else:
            lines.append(f"**decision:** skip")
        lines.append("\n---\n")

    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nГотово → {output_path}")


if __name__ == "__main__":
    main()