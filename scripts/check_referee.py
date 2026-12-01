#!/usr/bin/env python3
"""Standalone CLI / CI verifier for dv-harness Referee integrity and SVA hygiene.

Usage:
    python3 scripts/check_referee.py
    python3 scripts/check_referee.py --base HEAD
    python3 scripts/check_referee.py --sva-dir sandbox/fifo_sync/setter/drafts
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / ".claude" / "hooks"))

from check_sva_hygiene import lint_sva_file  # noqa: E402
from protect_referee import is_protected_path  # noqa: E402


def get_changed_files(base: str) -> list[str]:
    """Return tracked modified/staged/untracked files relative to repo root."""
    changed: set[str] = set()

    # Check if base commit exists (empty repo before first commit has no HEAD).
    rev_check = subprocess.run(
        ["git", "rev-parse", "--verify", base],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if rev_check.returncode == 0:
        for cmd in (
            ["git", "diff", "--name-only", base],
            ["git", "diff", "--cached", "--name-only"],
        ):
            res = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
            if res.returncode == 0:
                changed.update(line.strip() for line in res.stdout.splitlines() if line.strip())

    # Untracked files
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if untracked.returncode == 0:
        changed.update(line.strip() for line in untracked.stdout.splitlines() if line.strip())

    return sorted(changed)


def check_referee_git_integrity(base: str) -> list[str]:
    violations: list[str] = []
    for rel_path in get_changed_files(base):
        protected, reason = is_protected_path(rel_path)
        if protected:
            violations.append(f"{rel_path} ({reason})")
    return violations


def check_sva_directories(dirs: list[Path]) -> list[str]:
    warnings: list[str] = []
    for directory in dirs:
        if not directory.exists():
            continue
        for sv_file in sorted(directory.rglob("*.sv")) + sorted(directory.rglob("*.svh")):
            warnings.extend(lint_sva_file(sv_file))
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify dv-harness Referee integrity and SVA hygiene.")
    parser.add_argument("--base", default="HEAD", help="Git ref to diff against (default: HEAD)")
    parser.add_argument(
        "--sva-dir",
        action="append",
        default=[],
        help="Additional directory to scan for SVA hygiene warnings",
    )
    parser.add_argument(
        "--strict-sva",
        action="store_true",
        help="Exit non-zero if any SVA hygiene warnings are found",
    )
    args = parser.parse_args()

    violations = check_referee_git_integrity(args.base)
    if violations:
        print("FAIL: Protected Referee files have uncommitted changes:", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        print(
            "\nRevert unintended agent edits or review/commit them explicitly as a human engineer.",
            file=sys.stderr,
        )
        return 1
    else:
        print("OK: Referee files are intact (no uncommitted Referee modifications).")

    sva_dirs = [REPO_ROOT / "sandbox"] + [Path(d) for d in args.sva_dir]
    warnings = check_sva_directories(sva_dirs)
    if warnings:
        print("\nSVA HYGIENE WARNINGS:")
        for w in warnings:
            print(f"  - {w}")
        if args.strict_sva:
            return 2
    else:
        print("OK: SVA hygiene checks passed across scanned SystemVerilog files.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
