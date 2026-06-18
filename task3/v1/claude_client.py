import json
import os
import shlex
import subprocess
import time


class AgentError(RuntimeError):
    """Ошибка на шаге пайплайна: claude вернул ошибку или его не удалось разобрать."""


DEBUG = os.environ.get("PIPELINE_DEBUG", "0") == "1"


def run_claude(
    prompt: str,
    *,
    label: str,
    allowed_tools: str = "",
    schema: dict,
    max_turns: int = 6,
    timeout: int = 300,
) -> dict:
    """
    Запускает claude в headless-режиме (-p) и возвращает structured_output.

    label — короткое имя шага для лога ("Агент 1" и т.п.). Полную команду
    с промптом печатаем только при PIPELINE_DEBUG=1.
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

    print(f"[{label}] старт...")
    if DEBUG:
        print(f"[{label}] команда: {shlex.join(cmd)}")

    start = time.monotonic()
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as exc:
        raise AgentError("Команда 'claude' не найдена. Проверьте, что она в PATH.") from exc
    except subprocess.TimeoutExpired as exc:
        elapsed = time.monotonic() - start
        print(f"[{label}] таймаут после {elapsed:.0f}с")
        raise AgentError(f"claude не ответил за {timeout}с (прошло {elapsed:.0f}с).") from exc

    elapsed = time.monotonic() - start

    if result.returncode != 0:
        print(f"[{label}] ошибка, {elapsed:.1f}с")
        raise AgentError(
            f"claude завершился с кодом {result.returncode}: {result.stderr.strip()[:1000]}"
        )

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        print(f"[{label}] ошибка разбора JSON, {elapsed:.1f}с")
        raise AgentError(
            f"Не удалось разобрать JSON-ответ claude: {exc}\nВывод: {result.stdout[:2000]}"
        ) from exc

    if payload.get("is_error"):
        print(f"[{label}] агент сообщил об ошибке, {elapsed:.1f}с")
        raise AgentError(f"Агент сообщил об ошибке: {payload.get('result')}")

    structured = payload.get("structured_output")
    if structured is None:
        print(f"[{label}] нет structured_output, {elapsed:.1f}с")
        raise AgentError(f"В ответе нет structured_output. Полный ответ: {payload}")

    print(f"[{label}] готово за {elapsed:.1f}с")
    return structured