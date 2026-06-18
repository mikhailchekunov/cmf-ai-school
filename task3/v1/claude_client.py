import json
import shlex
import subprocess
import time


class AgentError(RuntimeError):
    """Ошибка на шаге пайплайна: claude вернул ошибку или его не удалось разобрать."""


def run_claude(
    prompt: str,
    *,
    allowed_tools: str = "",
    schema: dict,
    max_turns: int = 6,
    timeout: int = 300,
    verbose: bool = True,
) -> dict:
    """
    Запускает claude в headless-режиме (-p) и возвращает structured_output.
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

    if verbose:
        print(f"[run_claude] allowed_tools={allowed_tools!r} max_turns={max_turns} timeout={timeout}s")
        print(f"[run_claude] команда для ручного запуска в терминале:\n{shlex.join(cmd)}")

    start = time.monotonic()
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as exc:
        raise AgentError("Команда 'claude' не найдена. Проверьте, что она в PATH.") from exc
    except subprocess.TimeoutExpired as exc:
        elapsed = time.monotonic() - start
        raise AgentError(
            f"claude не ответил за {timeout}с (прошло {elapsed:.0f}с). "
            "Похоже на зависание, а не просто медленную работу. Попробуйте запустить "
            "команду из лога вручную в терминале и посмотреть, что происходит."
        ) from exc

    elapsed = time.monotonic() - start
    if verbose:
        print(f"[run_claude] завершилось за {elapsed:.1f}с, returncode={result.returncode}")
        if result.stderr.strip():
            print(f"[run_claude] stderr: {result.stderr.strip()[:500]}")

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