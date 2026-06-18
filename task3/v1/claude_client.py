import json
import subprocess


class AgentError(RuntimeError):
    """Ошибка на шаге пайплайна: claude вернул ошибку или его не удалось разобрать."""


def run_claude(
    prompt: str,
    *,
    allowed_tools: str = "",
    schema: dict,
    max_turns: int = 6,
    timeout: int = 300,
) -> dict:
    """
    Запускает claude в headless-режиме (-p) и возвращает structured_output —
    то есть уже разобранный Python-словарь, а не сырой текст ответа.
    """
    cmd = [
        "claude",
        "-p",
        prompt,
        "--output-format", "json",
        "--json-schema", json.dumps(schema, ensure_ascii=False),
        "--max-turns", str(max_turns),
    ]

    if allowed_tools:
        cmd += ["--allowedTools", allowed_tools]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as exc:
        raise AgentError(
            "Команда 'claude' не найдена. Проверьте, что она доступна в PATH."
        ) from exc

    if result.returncode != 0:
        raise AgentError(
            f"claude завершился с кодом {result.returncode}: {result.stderr.strip()[:1000]}"
        )

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise AgentError(
            f"Не удалось разобрать JSON-ответ claude: {exc}\nВывод: {result.stdout[:2000]}"
        ) from exc

    if payload.get("is_error"):
        raise AgentError(f"Агент сообщил об ошибке: {payload.get('result')}")

    structured = payload.get("structured_output")
    if structured is None:
        raise AgentError(f"В ответе нет structured_output. Полный ответ: {payload}")

    return structured