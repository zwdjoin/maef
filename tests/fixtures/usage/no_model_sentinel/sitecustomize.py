"""Local CLI-chain sentinel for model, network, and child-process attempts."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

_LOG = os.environ.get("MAEF_NO_MODEL_SENTINEL_LOG")
_MODEL_PREFIXES = ("openai", "anthropic", "google.generativeai", "google.genai")


def _record(kind: str) -> None:
    if not _LOG:
        return
    with Path(_LOG).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"kind": kind}, separators=(",", ":")) + "\n")


def _audit(event: str, args: tuple[object, ...]) -> None:
    if event == "subprocess.Popen":
        _record("child_process_attempt")
        raise RuntimeError("local MAEF CLI sentinel blocked child process")
    if event in {"socket.connect", "socket.getaddrinfo"}:
        _record("network_attempt")
        raise RuntimeError("local MAEF CLI sentinel blocked network access")
    if event == "import" and args and isinstance(args[0], str):
        module = args[0]
        if any(module == prefix or module.startswith(prefix + ".") for prefix in _MODEL_PREFIXES):
            _record("model_client_import")
            raise RuntimeError("local MAEF CLI sentinel blocked model client import")


sys.addaudithook(_audit)
