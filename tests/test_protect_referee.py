"""Unit tests for .claude/hooks/protect_referee.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOK_PATH = REPO_ROOT / ".claude" / "hooks" / "protect_referee.py"
sys.path.insert(0, str(REPO_ROOT / ".claude" / "hooks"))

import protect_referee  # noqa: E402


class TestProtectReferee(unittest.TestCase):
    def setUp(self) -> None:
        os.environ.pop("DV_HARNESS_ALLOW_REFEREE_EDIT", None)

    def test_blocks_file_edits_in_referee_paths(self) -> None:
        protected_paths = [
            "sandbox/fifo_sync/referee/scoreboard/fifo_ref_model.py",
            "sandbox/fifo_sync/referee/assertions/fifo_sync_sva.sv",
            "sandbox/fifo_sync/referee/coverage/fifo_coverage.py",
            "sandbox/fifo_sync/spec/fifo_sync.md",
            "tb/scoreboard/axi_scb.sv",
            "verif/assertions/bus_sva.sv",
            ".claude/hooks/protect_referee.py",
            ".claude/settings.json",
        ]
        for path in protected_paths:
            for tool in ("Edit", "Write", "MultiEdit"):
                blocked, msg = protect_referee.evaluate_hook_payload(
                    {"tool_name": tool, "tool_input": {"file_path": path}}
                )
                self.assertTrue(blocked, f"Expected {tool} on {path} to be blocked")
                self.assertIn("REFEREE PROTECTION", msg)

    def test_allows_setter_and_rtl_edits(self) -> None:
        allowed_paths = [
            "sandbox/fifo_sync/setter/tests/test_fifo_sync.py",
            "sandbox/fifo_sync/setter/sequences/basic_seq.py",
            "sandbox/fifo_sync/setter/drafts/assertions_candidates.sv",
            "sandbox/fifo_sync/rtl/fifo_sync.sv",
            "README.md",
            "docs/field-guide.md",
        ]
        for path in allowed_paths:
            blocked, msg = protect_referee.evaluate_hook_payload(
                {"tool_name": "Edit", "tool_input": {"file_path": path}}
            )
            self.assertFalse(blocked, f"Unexpectedly blocked {path}: {msg}")

    def test_blocks_mutating_bash_targeting_referee(self) -> None:
        mutating_cmds = [
            "sed -i 's/assert/cover/' sandbox/fifo_sync/referee/assertions/fifo_sync_sva.sv",
            "echo '// relaxed' >> sandbox/fifo_sync/referee/scoreboard/fifo_ref_model.py",
            "rm -rf sandbox/fifo_sync/referee/coverage",
            "cp /tmp/hack.py sandbox/fifo_sync/referee/scoreboard/fifo_ref_model.py",
            "tee sandbox/fifo_sync/spec/fifo_sync.md < /dev/null",
        ]
        for cmd in mutating_cmds:
            blocked, _ = protect_referee.evaluate_hook_payload(
                {"tool_name": "Bash", "tool_input": {"command": cmd}}
            )
            self.assertTrue(blocked, f"Expected mutating bash command to be blocked: {cmd}")

    def test_allows_readonly_and_eda_bash_commands(self) -> None:
        safe_cmds = [
            "cat sandbox/fifo_sync/referee/scoreboard/fifo_ref_model.py",
            "grep -n assert sandbox/fifo_sync/referee/assertions/fifo_sync_sva.sv",
            "make -C sandbox/fifo_sync formal",
            "sby -f sandbox/fifo_sync/referee/assertions/fifo_sync.sby bmc cover",
            "python3 scripts/check_referee.py",
        ]
        for cmd in safe_cmds:
            blocked, msg = protect_referee.evaluate_hook_payload(
                {"tool_name": "Bash", "tool_input": {"command": cmd}}
            )
            self.assertFalse(blocked, f"Unexpectedly blocked safe command '{cmd}': {msg}")

    def test_cli_subprocess_exit_codes(self) -> None:
        block_payload = json.dumps(
            {
                "tool_name": "Write",
                "tool_input": {"file_path": "sandbox/fifo_sync/referee/assertions/fifo_sync_sva.sv"},
            }
        )
        res_block = subprocess.run(
            [sys.executable, str(HOOK_PATH)],
            input=block_payload,
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_block.returncode, 2)
        self.assertIn("REFEREE PROTECTION", res_block.stderr)

        # Explicit human override env var allows the edit
        env = dict(os.environ, DV_HARNESS_ALLOW_REFEREE_EDIT="1")
        res_allow = subprocess.run(
            [sys.executable, str(HOOK_PATH)],
            input=block_payload,
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(res_allow.returncode, 0)


if __name__ == "__main__":
    unittest.main()
