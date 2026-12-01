"""Functional Coverage Model for fifo_sync.

REFEREE FILE — STRICTLY READ-ONLY TO AI AGENTS.
Agents must close uncovered bins via stimulus in `setter/`, never by editing this file.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class FifoCoverage:
    depth: int = 8
    bins: dict[str, int] = field(
        default_factory=lambda: {
            "empty_state": 0,
            "full_state": 0,
            "almost_empty_state": 0,
            "almost_full_state": 0,
            "push_while_empty": 0,
            "push_while_full_ignored": 0,
            "pop_while_empty_ignored": 0,
            "simul_push_pop_mid": 0,
            "simul_push_pop_full": 0,
            "pointer_wrap_around": 0,
            "reset_while_non_empty": 0,
        }
    )
    _total_pushes: int = 0

    def sample(
        self,
        *,
        rst_n: int,
        push: int,
        pop: int,
        count: int,
        empty: int,
        full: int,
    ) -> None:
        if not rst_n:
            if count > 0:
                self.bins["reset_while_non_empty"] += 1
            return

        if empty:
            self.bins["empty_state"] += 1
        if full:
            self.bins["full_state"] += 1
        if count == 1:
            self.bins["almost_empty_state"] += 1
        if count == self.depth - 1:
            self.bins["almost_full_state"] += 1

        if push and empty:
            self.bins["push_while_empty"] += 1
        if push and full:
            self.bins["push_while_full_ignored"] += 1
        if pop and empty:
            self.bins["pop_while_empty_ignored"] += 1

        if push and pop and (0 < count < self.depth):
            self.bins["simul_push_pop_mid"] += 1
        if push and pop and full:
            self.bins["simul_push_pop_full"] += 1

        if push and not full:
            prev_wraps = self._total_pushes // self.depth
            self._total_pushes += 1
            if (self._total_pushes // self.depth) > prev_wraps:
                self.bins["pointer_wrap_around"] += 1

    @property
    def hit_count(self) -> int:
        return sum(1 for v in self.bins.values() if v > 0)

    @property
    def total_bins(self) -> int:
        return len(self.bins)

    @property
    def coverage_pct(self) -> float:
        return 100.0 * self.hit_count / max(self.total_bins, 1)

    def uncovered_bins(self) -> list[str]:
        return [name for name, hits in self.bins.items() if hits == 0]

    def summary(self) -> str:
        lines = [
            f"Functional Coverage: {self.hit_count}/{self.total_bins} bins ({self.coverage_pct:.1f}%)"
        ]
        for name, hits in self.bins.items():
            status = "HIT " if hits > 0 else "MISS"
            lines.append(f"  [{status}] {name:<26s}: {hits}")
        return "\n".join(lines)
