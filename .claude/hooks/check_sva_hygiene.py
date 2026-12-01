#!/usr/bin/env python3
"""Claude Code PostToolUse hook checking SystemVerilog files for SVA anti-patterns.

Never trust "it compiles" on AI-generated SVA:
- Checks that every file with `assert property` also includes companion `cover property` witnesses.
- Flags vacuous `disable iff (1'b1)` / `disable iff (1)` disables.
- Flags trivially true consequents (`|-> 1'b1`, `|=> 1'b1`).
- Flags concurrent `assert property` blocks with no visible clock event or `default clocking`.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SV_EXTENSIONS = {".sv", ".svh"}


def strip_sv_comments(text: str) -> str:
    """Remove SystemVerilog // and /* ... */ comments while preserving line count."""
    def _replace_block(match: re.Match[str]) -> str:
        return "\n" * match.group(0).count("\n")

    no_block = re.sub(r"/\*.*?\*/", _replace_block, text, flags=re.DOTALL)
    no_line = re.sub(r"//[^\n]*", "", no_block)
    return no_line


def lint_sva_content(text: str, filename: str = "<input>") -> list[str]:
    """Return a list of SVA hygiene warnings for the given SystemVerilog source."""
    cleaned = strip_sv_comments(text)
    warnings: list[str] = []

    assert_props = re.findall(r"\bassert\s+property\b", cleaned)
    cover_props = re.findall(r"\bcover\s+property\b", cleaned)
    immediate_asserts = re.findall(r"\bassert\s*\(", cleaned)
    immediate_covers = re.findall(r"\bcover\s*\(", cleaned)

    total_asserts = len(assert_props) + len(immediate_asserts)
    total_covers = len(cover_props) + len(immediate_covers)

    if total_asserts == 0:
        return warnings

    # 1. Witness coverage check
    if total_covers == 0:
        warnings.append(
            f"{filename}: Found {total_asserts} assertion(s) with 0 `cover` witness(es). "
            "Add companion `cover property` / `cover(...)` witnesses to prove antecedents are reachable "
            "and assertions are not vacuously true."
        )
    elif len(assert_props) > 0 and len(cover_props) < len(assert_props):
        warnings.append(
            f"{filename}: Found {len(assert_props)} `assert property` block(s) but only "
            f"{len(cover_props)} `cover property` witness(es). Ensure every assertion has a non-vacuous witness."
        )

    # 2. Always-disabled assertions
    if re.search(r"\bdisable\s+iff\s*\(\s*(?:1'b1|1'd1|1'h1|1|true)\s*\)", cleaned, re.IGNORECASE):
        warnings.append(
            f"{filename}: Detected `disable iff (1)` / `disable iff (1'b1)` — this silently disables the assertion."
        )

    # 3. Trivially true consequents
    if re.search(r"\|[-=]>\s*(?:1'b1|1'd1|1'h1|1)\s*(?:;|\))", cleaned):
        warnings.append(
            f"{filename}: Detected trivially true consequent (`|-> 1'b1` or `|=> 1'b1`)."
        )

    # 4. Unclocked concurrent assertions
    has_clock = bool(
        re.search(r"@\s*\(\s*(?:posedge|negedge|edge)\b", cleaned)
        or re.search(r"\bdefault\s+clocking\b", cleaned)
    )
    if assert_props and not has_clock:
        warnings.append(
            f"{filename}: Found `assert property` without an explicit `@(posedge/negedge ...)` or `default clocking`."
        )

    return warnings


def lint_sva_file(path: Path) -> list[str]:
    if path.suffix.lower() not in SV_EXTENSIONS or not path.is_file():
        return []
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return lint_sva_content(content, str(path))


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        return 0

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return 0

    candidate_paths: list[str] = []
    for key in ("file_path", "path"):
        val = tool_input.get(key)
        if isinstance(val, str):
            candidate_paths.append(val)

    all_warnings: list[str] = []
    for raw_path in candidate_paths:
        all_warnings.extend(lint_sva_file(Path(raw_path)))

    if all_warnings:
        banner = "[dv-harness] SVA HYGIENE WARNING(S):\n" + "\n".join(f"  - {w}" for w in all_warnings)
        # Emit structured additionalContext so Claude sees the feedback without aborting the edit.
        response = {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": banner,
            }
        }
        print(json.dumps(response))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
