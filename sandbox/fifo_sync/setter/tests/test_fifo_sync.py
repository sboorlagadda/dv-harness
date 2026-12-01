"""cocotb verification tests for fifo_sync (Setter workspace).

Imports the read-only Referee scoreboard and coverage model from `referee/`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge

SANDBOX_ROOT = Path(__file__).resolve().parents[2]
for rel in ("referee/scoreboard", "referee/coverage", "setter/sequences"):
    p = str(SANDBOX_ROOT / rel)
    if p not in sys.path:
        sys.path.insert(0, p)

from basic_seq import (  # noqa: E402
    FifoTxn,
    fill_and_drain_sequence,
    random_traffic_sequence,
    reset_sequence,
    simultaneous_push_pop_sequence,
)
from fifo_coverage import FifoCoverage  # noqa: E402
from fifo_ref_model import FifoObs, FifoScoreboard  # noqa: E402


async def drive_sequence(
    dut,
    txns: list[FifoTxn],
    scb: FifoScoreboard,
    cov: FifoCoverage,
    start_cycle: int = 0,
) -> int:
    """Drive a list of cycle transactions, checking DUT outputs against the Referee.

    Always drives inputs in a writable phase (t=0 or FallingEdge) and exits on
    FallingEdge so consecutive calls to drive_sequence never collide with ReadOnly.
    """
    cycle = start_cycle
    for txn in txns:
        dut.rst_n.value = txn.rst_n
        dut.push.value = txn.push
        dut.wdata.value = txn.wdata
        dut.pop.value = txn.pop

        # Sample pre-edge combinational state & functional coverage, then advance clock.
        await ReadOnly()
        obs = FifoObs(
            rdata=int(dut.rdata.value),
            full=int(dut.full.value),
            empty=int(dut.empty.value),
            count=int(dut.count.value),
        )
        if cycle > 0:
            scb.check_outputs(obs, cycle=cycle)
            cov.sample(
                rst_n=txn.rst_n,
                push=txn.push,
                pop=txn.pop,
                count=obs.count,
                empty=obs.empty,
                full=obs.full,
            )

        await RisingEdge(dut.clk)
        scb.step(rst_n=txn.rst_n, push=txn.push, wdata=txn.wdata, pop=txn.pop)
        cycle += 1

        # Move to FallingEdge (writable phase, all NBA updates settled) before next drive
        await FallingEdge(dut.clk)
        scb.check_outputs(
            FifoObs(
                rdata=int(dut.rdata.value),
                full=int(dut.full.value),
                empty=int(dut.empty.value),
                count=int(dut.count.value),
            ),
            cycle=cycle,
        )

    return cycle


@cocotb.test()
async def test_reset_and_basic_fill_drain(dut):
    """Directed fill, overflow-ignore, drain, and underflow-ignore sanity test."""
    cocotb.start_soon(Clock(dut.clk, 10, "ns").start())
    scb = FifoScoreboard(depth=8, data_width=8)
    cov = FifoCoverage(depth=8)

    cycle = await drive_sequence(dut, reset_sequence(3), scb, cov, start_cycle=0)
    await drive_sequence(dut, fill_and_drain_sequence(depth=8), scb, cov, start_cycle=cycle)
    dut._log.info("Passed basic fill/drain (%d cycles checked).", scb.cycles_checked)


@cocotb.test()
async def test_simultaneous_push_pop(dut):
    """Exercises simultaneous push + pop across wrap-around (catches BUG_INJECT)."""
    cocotb.start_soon(Clock(dut.clk, 10, "ns").start())
    scb = FifoScoreboard(depth=8, data_width=8)
    cov = FifoCoverage(depth=8)

    cycle = await drive_sequence(dut, reset_sequence(3), scb, cov, start_cycle=0)
    await drive_sequence(dut, simultaneous_push_pop_sequence(depth=8), scb, cov, start_cycle=cycle)
    dut._log.info("Passed simultaneous push+pop (%d cycles checked).", scb.cycles_checked)


@cocotb.test()
async def test_constrained_random_traffic(dut):
    """Deterministic seeded random traffic reporting Referee functional coverage holes."""
    seed = int(os.environ.get("RANDOM_SEED", "2026"))
    dut._log.info("Running test_constrained_random_traffic with RANDOM_SEED=%d", seed)

    cocotb.start_soon(Clock(dut.clk, 10, "ns").start())
    scb = FifoScoreboard(depth=8, data_width=8)
    cov = FifoCoverage(depth=8)

    cycle = await drive_sequence(dut, reset_sequence(3), scb, cov, start_cycle=0)
    await drive_sequence(
        dut,
        random_traffic_sequence(seed=seed, cycles=80),
        scb,
        cov,
        start_cycle=cycle,
    )

    dut._log.info("\n%s", cov.summary())
    uncovered = cov.uncovered_bins()
    if uncovered:
        dut._log.info(
            "Uncovered Referee bins (try `/coverage-closure` to close via setter/sequences/): %s",
            uncovered,
        )
