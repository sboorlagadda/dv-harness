"""Reusable stimulus sequences for fifo_sync (Setter workspace).

AI agents are encouraged to extend this module with new sequences to close
functional coverage holes reported by `referee/coverage/fifo_coverage.py`.
"""

from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class FifoTxn:
    """Single-cycle stimulus vector driven on the FIFO interface."""

    rst_n: int = 1
    push: int = 0
    wdata: int = 0
    pop: int = 0


def reset_sequence(cycles: int = 3) -> list[FifoTxn]:
    return [FifoTxn(rst_n=0, push=0, wdata=0, pop=0) for _ in range(cycles)]


def fill_and_drain_sequence(depth: int = 8) -> list[FifoTxn]:
    """Fill to full, attempt one overflow push, drain to empty, attempt one underflow pop."""
    txns: list[FifoTxn] = []
    # Fill to capacity
    for i in range(depth):
        txns.append(FifoTxn(rst_n=1, push=1, wdata=(0xA0 + i) & 0xFF, pop=0))
    # Attempt push while full (must be ignored per INV-02)
    txns.append(FifoTxn(rst_n=1, push=1, wdata=0xEE, pop=0))
    # Drain completely
    for _ in range(depth):
        txns.append(FifoTxn(rst_n=1, push=0, wdata=0x00, pop=1))
    # Attempt pop while empty (must be ignored per INV-03)
    txns.append(FifoTxn(rst_n=1, push=0, wdata=0x00, pop=1))
    return txns


def simultaneous_push_pop_sequence(depth: int = 8) -> list[FifoTxn]:
    """Pre-fill halfway, then exercise sustained simultaneous push + pop across wrap-around."""
    txns: list[FifoTxn] = []
    half = max(depth // 2, 2)
    for i in range(half):
        txns.append(FifoTxn(rst_n=1, push=1, wdata=(0x10 + i) & 0xFF, pop=0))
    for i in range(depth + 4):
        txns.append(FifoTxn(rst_n=1, push=1, wdata=(0x50 + i) & 0xFF, pop=1))
    for _ in range(half):
        txns.append(FifoTxn(rst_n=1, push=0, wdata=0x00, pop=1))
    return txns


def random_traffic_sequence(seed: int = 42, cycles: int = 80) -> list[FifoTxn]:
    """Deterministic constrained-random push/pop burst traffic."""
    rng = random.Random(seed)
    txns: list[FifoTxn] = []
    for _ in range(cycles):
        push = 1 if rng.random() < 0.55 else 0
        pop = 1 if rng.random() < 0.50 else 0
        wdata = rng.randint(0, 0xFF)
        txns.append(FifoTxn(rst_n=1, push=push, wdata=wdata, pop=pop))
    return txns
