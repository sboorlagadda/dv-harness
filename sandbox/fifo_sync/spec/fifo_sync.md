# Specification: `fifo_sync` (Synchronous FWFT FIFO)

> **Referee Document (Read-Only to AI Agents)** — This specification is the authoritative source of truth for the `fifo_sync` sandbox block.

## 1. Overview

`fifo_sync` is a parameterized, single-clock, First-Word Fall-Through (FWFT) synchronous FIFO designed as an IP-safe verification playground for `dv-harness`.

## 2. Parameters

| Parameter | Default | Constraints | Description |
| :--- | :---: | :--- | :--- |
| `DATA_WIDTH` | `8` | `>= 1` | Payload data width in bits |
| `DEPTH` | `8` | Power of 2, `>= 2` | Number of entries |
| `COUNT_WIDTH` | `$clog2(DEPTH) + 1` | Derived | Bit width of `count` (`0 .. DEPTH`) |

## 3. Port Interface

| Signal | Dir | Width | Description |
| :--- | :---: | :---: | :--- |
| `clk` | In | `1` | Rising-edge system clock |
| `rst_n` | In | `1` | Synchronous active-low reset |
| `push` | In | `1` | Request to enqueue `wdata` on next `posedge clk` |
| `wdata` | In | `DATA_WIDTH` | Write payload sampled when `push && !full` |
| `pop` | In | `1` | Request to dequeue current `rdata` on next `posedge clk` |
| `rdata` | Out | `DATA_WIDTH` | FWFT read data (combinational view of head entry when `!empty`; `0` when `empty`) |
| `full` | Out | `1` | High iff `count == DEPTH` |
| `empty` | Out | `1` | High iff `count == 0` |
| `count` | Out | `COUNT_WIDTH` | Current occupancy (`0` to `DEPTH` inclusive) |

## 4. Behavioral Invariants

- **`INV-01` (Synchronous Reset):** On `posedge clk` when `rst_n == 0`, `count <= 0`, `empty == 1`, `full == 0`, and internal read/write pointers reset to `0`.
- **`INV-02` (Overflow Protection / No Bypass on Full):** When `full == 1`, `push` is **ignored** regardless of `pop`. Data already stored in the FIFO must never be overwritten.
- **`INV-03` (Underflow Protection):** When `empty == 1`, `pop` is **ignored**. `count` must remain `0` and pointers must not advance.
- **`INV-04` (Simultaneous Push & Pop):** When `!full && !empty && push && pop`, both enqueue and dequeue occur on the same `posedge clk`. `count` **must remain unchanged**, while both read and write pointers advance by `1`.
- **`INV-05` (Flag Consistency):**
  - `empty == (count == 0)`
  - `full  == (count == DEPTH)`
  - `!(empty && full)` always holds (`DEPTH >= 2`).
  - `count <= DEPTH` always holds.
- **`INV-06` (FIFO Ordering & Data Integrity):** Every accepted `wdata` emerges on `rdata` in strict First-In, First-Out order with zero corruption or duplication across pointer wrap-around.
