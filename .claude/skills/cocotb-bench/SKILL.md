---
name: cocotb-bench
description: Build or extend Python cocotb testbenches, directed sequences, and constrained-random stimulus against a read-only Referee scoreboard and coverage model.
---

# Skill: Python cocotb Testbench & Stimulus Authoring

Frontier models are significantly stronger at Python than intricate UVM macro hierarchies, and `cocotb` co-simulates natively with Verilator, Icarus Verilog, VCS, Questa, Xcelium, and Riviera-PRO.

## Guardrails

- Write testbenches and stimulus strictly in `setter/tests/` and `setter/sequences/`.
- Import golden models and coverage collectors from `referee/scoreboard/` and `referee/coverage/` as **read-only**.
- Never weaken or bypass a scoreboard check to make a test pass.

## Workflow

1. **Inspect DUT interface and Referee contracts:**
   - Check RTL ports (via `naja-scope` MCP or module header), `spec/`, `referee/scoreboard/`, and `referee/coverage/`.
   - Note reset polarity, clock period, handshake protocol (`valid`/`ready`, `push`/`pop`, AXI/APB/SPI), and backpressure rules.

2. **Structure clean, composable stimulus:**
   - Separate reusable sequences (`setter/sequences/`) from test entrypoints (`setter/tests/`).
   - Always log the active random seed (`COCOTB_RANDOM_SEED` / `random.Random(seed)`) at the start of every randomized test.
   - Drive DUT inputs synchronously on `RisingEdge(dut.clk)` and sample outputs cleanly after settlement (`ReadOnly()` or next edge) to prevent delta-cycle races.

3. **Include corner-case scenarios by default:**
   - Reset mid-transaction and back-to-back reset pulses
   - Boundary conditions (empty, almost-empty, full, almost-full, pointer wrap-around)
   - Simultaneous handshakes (e.g., push + pop on same cycle when full and when empty)
   - Backpressure stalls and bursty traffic

4. **Close the loop:**
   - Run the simulator (`make -C sandbox/fifo_sync sim` or project Makefile) with waveform capture enabled.
   - Report pass/fail counts, functional coverage summary, and waveform path.
   - Run `python3 scripts/check_referee.py` to confirm zero Referee edits.
