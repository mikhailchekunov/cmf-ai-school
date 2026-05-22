import re
from pathlib import Path
import urllib.request
import json

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gemma4:e2b"

def call_ollama(prompt: str, max_tokens: int = 500) -> str:
    payload = json.dumps({
        "model": MODEL,
        "prompt": prompt,
        "stream": False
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
        role_match = re.search(r"role:\s*(.+)", employee)
        name = name_match.group(1).strip() if name_match else f"#{i}"
        role = role_match.group(1).strip() if role_match else ""

        # Вызов 1 — решение
        p1 = prompt_decision.replace("{employee}", employee).replace("{news}", news)
        decision_raw = call_ollama(p1)

        decision = "HOOK" if decision_raw.upper().startswith("HOOK") else "SKIP"

        reason = ""
        skip_type = ""
        if decision == "SKIP":
            reason_match = re.search(r"reason:\s*(.+)", decision_raw, re.IGNORECASE)
            type_match = re.search(r"type:\s*(.+)", decision_raw, re.IGNORECASE)
            reason = reason_match.group(1).strip() if reason_match else "—"
            skip_type = type_match.group(1).strip() if type_match else "—"

        print(f"[{i}/{len(employees)}] {name}... {decision}", end=" ")

        # Вызов 2 — hook только если HOOK
        hook = ""
        angle = ""
        if decision == "HOOK":
            p2 = prompt_hook.replace("{employee}", employee).replace("{news}", news)
            hook_raw = call_ollama(p2)
            hook_match = re.search(r'hook:\s*"?(.+?)"?\s*$', hook_raw, re.IGNORECASE | re.MULTILINE)
            angle_match = re.search(r"angle:\s*(.+)", hook_raw, re.IGNORECASE)
            hook = hook_match.group(1).strip() if hook_match else hook_raw.strip()
            angle = angle_match.group(1).strip() if angle_match else "—"

        print(hook[:60] if hook else "")

        results.append((name, role, decision, hook, angle, reason, skip_type))

        # Собираем result.md
    news_title = next((l.lstrip("# ").strip() for l in news.splitlines() if l.startswith("#")), "Новость")

    lines = [
        f"# Результаты\n",
        f"**Новость:** {news_title}  ",
        f"**Сотрудников:** {len(results)}\n",
        "---\n"
    ]

    for name, role, decision, hook, angle, reason, skip_type in results:
        if decision == "HOOK":
            lines += [
                f"- name: {name}",
                f"  role: {role}",
                f"  decision: hook",
                f'  hook: "{hook}"',
                f"  angle: {angle}",
                ""
            ]
        else:
            lines += [
                f"- name: {name}",
                f"  role: {role}",
                f"  decision: skip",
                f"  reason: {reason}",
                f"  type: {skip_type}",
                ""
            ]
        lines.append("---\n")

    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nГотово → {output_path}")


if __name__ == "__main__":
    main()