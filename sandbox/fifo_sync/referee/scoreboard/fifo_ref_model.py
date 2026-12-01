"""Deterministic Golden Reference Model & Scoreboard for fifo_sync.

REFEREE FILE — STRICTLY READ-ONLY TO AI AGENTS.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class FifoObs:
    rdata: int
    full: int
    empty: int
    count: int


class FifoScoreboard:
    """Cycle-accurate golden reference model for synchronous FWFT FIFO."""

    def __init__(self, depth: int = 8, data_width: int = 8) -> None:
        self.depth = depth
        self.data_mask = (1 << data_width) - 1
        self._queue: deque[int] = deque()
        self.cycles_checked: int = 0
        self.pushes_accepted: int = 0
        self.pops_accepted: int = 0

    def reset(self) -> None:
        self._queue.clear()

    @property
    def expected_count(self) -> int:
        return len(self._queue)

    @property
    def expected_empty(self) -> int:
        return 1 if len(self._queue) == 0 else 0

    @property
    def expected_full(self) -> int:
        return 1 if len(self._queue) == self.depth else 0

    @property
    def expected_rdata(self) -> int:
        return self._queue[0] if self._queue else 0

    def check_outputs(self, obs: FifoObs, cycle: int) -> None:
        """Compare observed DUT outputs against golden model state."""
        self.cycles_checked += 1
        mismatches: list[str] = []

        if obs.count != self.expected_count:
            mismatches.append(f"count exp={self.expected_count} got={obs.count}")
        if obs.empty != self.expected_empty:
            mismatches.append(f"empty exp={self.expected_empty} got={obs.empty}")
        if obs.full != self.expected_full:
            mismatches.append(f"full exp={self.expected_full} got={obs.full}")
        if obs.rdata != self.expected_rdata:
            mismatches.append(
                f"rdata exp=0x{self.expected_rdata:02x} got=0x{obs.rdata:02x}"
            )

        if mismatches:
            raise AssertionError(
                f"[FIFO_SCB] Scoreboard mismatch at cycle={cycle}: "
                + ", ".join(mismatches)
                + f" | golden_queue={list(self._queue)}"
            )

    def step(self, rst_n: int, push: int, wdata: int, pop: int) -> None:
        """Advance golden model across one rising clock edge."""
        if not rst_n:
            self.reset()
            return

        do_push = bool(push) and not bool(self.expected_full)
        do_pop = bool(pop) and not bool(self.expected_empty)

        if do_pop:
            self._queue.popleft()
            self.pops_accepted += 1

        if do_push:
            self._queue.append(wdata & self.data_mask)
            self.pushes_accepted += 1
