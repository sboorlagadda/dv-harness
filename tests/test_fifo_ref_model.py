"""Unit tests for sandbox/fifo_sync Referee scoreboard and coverage models."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SANDBOX = REPO_ROOT / "sandbox" / "fifo_sync"
sys.path.insert(0, str(SANDBOX / "referee" / "scoreboard"))
sys.path.insert(0, str(SANDBOX / "referee" / "coverage"))

from fifo_coverage import FifoCoverage  # noqa: E402
from fifo_ref_model import FifoObs, FifoScoreboard  # noqa: E402


class TestFifoRefereeModels(unittest.TestCase):
    def test_scoreboard_tracks_fwft_and_catches_buggy_count(self) -> None:
        scb = FifoScoreboard(depth=4, data_width=8)
        scb.step(rst_n=0, push=0, wdata=0, pop=0)
        scb.check_outputs(FifoObs(rdata=0, full=0, empty=1, count=0), cycle=1)

        # Push 0x11 and 0x22
        scb.step(rst_n=1, push=1, wdata=0x11, pop=0)
        scb.check_outputs(FifoObs(rdata=0x11, full=0, empty=0, count=1), cycle=2)

        scb.step(rst_n=1, push=1, wdata=0x22, pop=0)
        scb.check_outputs(FifoObs(rdata=0x11, full=0, empty=0, count=2), cycle=3)

        # Simultaneous push 0x33 + pop 0x11 -> count stays 2, head becomes 0x22
        scb.step(rst_n=1, push=1, wdata=0x33, pop=1)
        scb.check_outputs(FifoObs(rdata=0x22, full=0, empty=0, count=2), cycle=4)

        # Simulate BUG_INJECT drift (count erroneously became 3)
        with self.assertRaises(AssertionError) as ctx:
            scb.check_outputs(FifoObs(rdata=0x22, full=0, empty=0, count=3), cycle=5)
        self.assertIn("FIFO_SCB", str(ctx.exception))

    def test_coverage_tracks_bins_and_holes(self) -> None:
        cov = FifoCoverage(depth=4)
        cov.sample(rst_n=1, push=1, pop=0, count=0, empty=1, full=0)
        cov.sample(rst_n=1, push=1, pop=1, count=2, empty=0, full=0)
        self.assertGreater(cov.bins["push_while_empty"], 0)
        self.assertGreater(cov.bins["simul_push_pop_mid"], 0)
        self.assertIn("reset_while_non_empty", cov.uncovered_bins())
        self.assertIn("simul_push_pop_full", cov.uncovered_bins())


if __name__ == "__main__":
    unittest.main()
