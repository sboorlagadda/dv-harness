"""Unit tests for .claude/hooks/check_sva_hygiene.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / ".claude" / "hooks"))

import check_sva_hygiene  # noqa: E402


class TestSvaHygiene(unittest.TestCase):
    def test_flags_missing_cover_witness(self) -> None:
        sv = """
        module m(input logic clk, rst_n, req, gnt);
            a_req_gnt: assert property (@(posedge clk) disable iff (!rst_n) req |=> gnt);
        endmodule
        """
        warnings = check_sva_hygiene.lint_sva_content(sv, "draft.sv")
        self.assertTrue(any("0 `cover` witness" in w for w in warnings), warnings)

    def test_flags_disable_iff_one_and_tautology(self) -> None:
        sv = """
        module m(input logic clk, a);
            a_bad: assert property (@(posedge clk) disable iff (1'b1) a |-> 1'b1);
            c_bad: cover property (@(posedge clk) a);
        endmodule
        """
        warnings = check_sva_hygiene.lint_sva_content(sv, "bad.sv")
        self.assertTrue(any("disable iff (1)" in w for w in warnings), warnings)
        self.assertTrue(any("trivially true consequent" in w for w in warnings), warnings)

    def test_flags_unclocked_concurrent_assertion(self) -> None:
        sv = """
        module m(input logic a, b);
            a_unclocked: assert property (a |-> b);
            c_unclocked: cover property (a && b);
        endmodule
        """
        warnings = check_sva_hygiene.lint_sva_content(sv, "unclocked.sv")
        self.assertTrue(any("without an explicit" in w for w in warnings), warnings)

    def test_clean_sva_with_cover_witness_passes(self) -> None:
        sv = """
        module m(input logic clk, rst_n, req, gnt);
            a_req_gnt: assert property (@(posedge clk) disable iff (!rst_n) req |=> gnt);
            c_req_gnt: cover property (@(posedge clk) disable iff (!rst_n) req ##1 gnt);
        endmodule
        """
        warnings = check_sva_hygiene.lint_sva_content(sv, "clean.sv")
        self.assertEqual(warnings, [])

    def test_sandbox_referee_sva_is_clean(self) -> None:
        sva_file = REPO_ROOT / "sandbox" / "fifo_sync" / "referee" / "assertions" / "fifo_sync_sva.sv"
        warnings = check_sva_hygiene.lint_sva_file(sva_file)
        self.assertEqual(warnings, [], f"Unexpected SVA warnings on sandbox referee: {warnings}")


if __name__ == "__main__":
    unittest.main()
