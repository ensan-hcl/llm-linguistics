import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from .data import Request, Run, parse_json

STARTUP_RECONNECT = re.compile(
    r"Reconnecting\.\.\. \d+/\d+ \(unexpected status 403 Forbidden: Unknown error, "
    r"url: wss://chatgpt\.com/backend-api/codex/responses, cf-ray: [0-9a-f]+-[A-Z]+\)"
)

HTTPS_FALLBACK = "Falling back from WebSockets to HTTPS transport."

BUNDLED_CODEX = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex")


def find_codex() -> str:
    if executable := shutil.which("codex"):
        return executable
    if BUNDLED_CODEX.is_file():
        return str(BUNDLED_CODEX)
    raise FileNotFoundError("Codex CLI not found; pass --executable.")


def parse_events(stdout: str, *, allow_startup_reconnect: bool = False) -> tuple[str, str]:
    thread_id = None
    output = None
    completed = False
    model_events = False
    for line in stdout.splitlines():
        if not line.strip():
            continue
        event: dict[str, Any] = parse_json(line)
        kind = event["type"]
        if kind == "thread.started":
            thread_id = event["thread_id"]
        elif kind == "turn.completed":
            completed = True
        elif kind == "turn.started":
            pass
        elif kind in {"item.started", "item.updated", "item.completed"}:
            item = event["item"]
            if (
                allow_startup_reconnect
                and not model_events
                and item["type"] == "error"
                and item.get("message", "").startswith(HTTPS_FALLBACK)
            ):
                continue
            model_events = True
            if item["type"] not in {"reasoning", "agent_message"}:
                raise ValueError(f"Disallowed Codex event: {item['type']}")
            if kind == "item.completed" and item["type"] == "agent_message":
                output = item["text"]
        elif (
            kind == "error"
            and allow_startup_reconnect
            and not model_events
            and STARTUP_RECONNECT.fullmatch(event.get("message", ""))
        ):
            continue
        else:
            raise ValueError(f"Unexpected Codex event: {kind}")
    if not completed or not thread_id or output is None:
        raise ValueError("Codex did not return a completed, tool-free response.")
    return thread_id, output


def query(
    request: Request,
    run: Run,
    *,
    executable: str | None = None,
    timeout: float = 120,
    allow_startup_reconnect: bool = False,
) -> tuple[str, str]:
    with TemporaryDirectory(prefix="llm-linguistics-oracle-") as directory:
        result = subprocess.run(
            [
                executable or find_codex(),
                "--ask-for-approval",
                "never",
                "exec",
                "--model",
                run.model,
                "--effort",
                run.effort,
                "--sandbox",
                "read-only",
                "--web-search",
                "disabled",
                "--no-read-memories",
                "--no-subagents",
                "--ignore-user-config",
                "--ephemeral",
                "--skip-git-repo-check",
                "--cd",
                directory,
                "--json",
                "-",
            ],
            input=request.prompt,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    if result.returncode:
        raise RuntimeError(f"Codex CLI failed ({result.returncode}): {result.stderr.strip()}")
    return parse_events(result.stdout, allow_startup_reconnect=allow_startup_reconnect)
