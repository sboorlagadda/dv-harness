#!/usr/bin/env python3
"""Claude Code PreToolUse hook enforcing the Setter vs. Referee boundary.

Mechanically blocks edits, writes, and file-mutating shell commands targeting
protected Referee paths (referee/, scoreboard/, assertions/, coverage/, spec/)
as well as this guard script itself.

To intentionally unlock Referee files for human-directed promotion:
    DV_HARNESS_ALLOW_REFEREE_EDIT=1 claude
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import sys
from pathlib import PurePosixPath
from typing import Iterable

PROTECTED_DIRS = {
    "referee",
    "scoreboard",
    "scoreboards",
    "assertions",
    "coverage",
    "spec",
    "specs",
}

PROTECTED_FILES = {
    ".claude/hooks/protect_referee.py",
    ".claude/settings.json",
}

# Patterns that indicate a Bash command may write to, overwrite, or delete files.
MUTATING_BASH_PATTERNS = [
    re.compile(r"(^|[;&|\s])(?:>>?|1>|2>|&>)\s*([^\s;&|]+)"),
    re.compile(r"\btee\b(?:\s+-[a-zA-Z]+)*\s+([^\s;&|]+)"),
    re.compile(r"\bsed\b[^\n;&|]*\s-i(?:\S*)?[^\n;&|]*"),
    re.compile(r"\bperl\b[^\n;&|]*\s-[a-zA-Z]*i[^\n;&|]*"),
    re.compile(r"\b(?:rm|mv|cp|truncate|chmod|chown|touch)\b[^\n;&|]*"),
    re.compile(r"\bgit\s+(?:checkout|restore|reset|rm|mv)\b[^\n;&|]*"),
    re.compile(r"\bpython3?\s+-c\b[^\n;&|]*(?:open\(|write_text|write_bytes|unlink|rmtree)"),
]


def normalize_path(raw_path: str) -> str:
    """Normalize a path to clean forward-slash form."""
    cleaned = raw_path.strip().strip("\"'")
    cleaned = cleaned.replace("\\", "/")
    cleaned = posixpath.normpath(cleaned)
    return cleaned


def is_protected_path(raw_path: str) -> tuple[bool, str]:
    """Return (is_protected, reason) for a candidate filesystem path."""
    if not raw_path:
        return False, ""

    norm = normalize_path(raw_path)
    parts = [p for p in PurePosixPath(norm).parts if p not in ("/", ".", "")]

    # Allow agent drafts inside setter/drafts/ even if a filename mentions 'assertions'.
    for idx in range(len(parts) - 1):
        if parts[idx] == "setter" and parts[idx + 1] == "drafts":
            return False, ""

    # Protect the guard itself against tampering.
    for protected_file in PROTECTED_FILES:
        if norm == protected_file or norm.endswith("/" + protected_file):
            return True, f"harness guard file '{protected_file}' is read-only to agents"

    # Protect Referee directories (any directory component in PROTECTED_DIRS).
    dir_parts = parts[:-1] if "." in (parts[-1] if parts else "") else parts
    for part in dir_parts:
        if part.lower() in PROTECTED_DIRS:
            return True, f"path '{raw_path}' lies inside protected Referee directory '{part}/'"

    # Also catch direct reference to a protected directory name itself (e.g., `rm -rf referee`).
    if parts and parts[-1].lower() in PROTECTED_DIRS:
        return True, f"path '{raw_path}' targets protected Referee directory '{parts[-1]}/'"

    return False, ""


def extract_paths_from_tool(tool_name: str, tool_input: dict) -> list[str]:
    """Extract target file paths from standard Claude Code file-editing tools."""
    paths: list[str] = []
    for key in ("file_path", "path", "notebook_path"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            paths.append(val)

    edits = tool_input.get("edits")
    if isinstance(edits, list):
        for item in edits:
            if isinstance(item, dict):
                val = item.get("file_path") or item.get("path")
                if isinstance(val, str) and val.strip():
                    paths.append(val)
    return paths


def check_bash_command(command: str) -> tuple[bool, str]:
    """Check whether a Bash command attempts to mutate any protected Referee path."""
    if not command or not command.strip():
        return False, ""

    # Split into sub-commands on newlines/semicolons/&&/|| for sharper detection.
    segments = re.split(r"(?:&&|\|\||;|\n)", command)
    for seg in segments:
        seg_stripped = seg.strip()
        if not seg_stripped:
            continue

        is_mutating = any(pat.search(seg_stripped) for pat in MUTATING_BASH_PATTERNS)
        if not is_mutating:
            continue

        # Scan tokens in the mutating segment for protected paths.
        tokens = re.findall(r"""(?:"[^"]*"|'[^']*'|[^\s><|&;]+)""", seg_stripped)
        for token in tokens:
            # Handle redirection attached to path like `>referee/foo.sv`
            cleaned = re.sub(r"^(?:[0-9&]*>>?)", "", token).strip("\"'")
            if not cleaned or cleaned.startswith("-"):
                continue
            protected, reason = is_protected_path(cleaned)
            if protected:
                return True, f"mutating shell command blocked: {reason}"

    return False, ""


def evaluate_hook_payload(payload: dict) -> tuple[bool, str]:
    """Evaluate a Claude Code PreToolUse JSON payload.

    Returns (blocked, message).
    """
    if os.environ.get("DV_HARNESS_ALLOW_REFEREE_EDIT") == "1":
        return False, ""

    tool_name = str(payload.get("tool_name", ""))
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return False, ""

    if tool_name in {"Edit", "Write", "MultiEdit", "NotebookEdit"}:
        for path in extract_paths_from_tool(tool_name, tool_input):
            protected, reason = is_protected_path(path)
            if protected:
                return True, format_block_message(reason)

    elif tool_name == "Bash":
        command = str(tool_input.get("command", ""))
        blocked, reason = check_bash_command(command)
        if blocked:
            return True, format_block_message(reason)

    return False, ""


def format_block_message(reason: str) -> str:
    return (
        "[dv-harness] REFEREE PROTECTION BLOCKED THIS ACTION\n"
        f"Reason: {reason}\n\n"
        "Setter vs. Referee rule: The AI agent (Setter) must never modify, weaken, or\n"
        "delete Referee files (scoreboards, validated assertions, coverage models, specs).\n"
        "- Place new candidate assertions in `setter/drafts/` for human review.\n"
        "- Put stimulus/sequence changes in `setter/sequences/` or `setter/tests/`.\n"
        "- If a human engineer explicitly wants to promote changes into `referee/`,\n"
        "  re-run with `DV_HARNESS_ALLOW_REFEREE_EDIT=1`."
    )


def main(argv: Iterable[str] | None = None) -> int:
    _ = argv
    raw = sys.stdin.read().strip()
    if not raw:
        return 0

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    blocked, message = evaluate_hook_payload(payload)
    if blocked:
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
