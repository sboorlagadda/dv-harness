---
name: uvm-port-sync
description: Synchronize UVM 1.2 interfaces, drivers, monitors, sequence items, and TB bindings after RTL port churn while respecting the Setter vs. Referee boundary.
---

# Skill: UVM Port-Churn Synchronization

In active ASIC tape-out cycles, RTL port lists, parameter widths, and struct definitions churn constantly. Keeping UVM environments compiling and cleanly wired across port churn is high-friction boilerplate where AI saves hours — **as long as it never silently alters Referee checkers**.

## Guardrails

- **Never modify Referee files** (`referee/`, `scoreboard/`, `assertions/`, `coverage/`, `spec/`). If an RTL port rename, width change, or new sideband signal impacts a scoreboard, SVA binder, or covergroup, **list the exact required Referee diff for human review** instead of editing it yourself.
- **Ground every port change in elaborated RTL or `git diff`**, never guess widths, polarities, or clocking block directions.

## Workflow

1. **Diff the RTL interface accurately:**
   - Inspect `git diff` on the RTL module header (or query elaborated ports via `AMIQ DVT MCP` / `naja-scope` MCP).
   - Build a concise Port Delta Table: `Signal | Change (Added / Removed / Renamed / Width Changed) | Dir | Clock Domain | Reset Polarity`.

2. **Locate all affected UVM / TB files:**
   - Use AMIQ DVT MCP semantic references (or `rg` over `tb/` / `verif/`) to find every reference across:
     - SystemVerilog `interface` + `clocking` blocks + `modport`s
     - Top-level testbench (`tb_top.sv`) DUT port bindings
     - UVM `uvm_sequence_item` fields & `uvm_field_*` macros / `do_copy` / `do_compare`
     - UVM `driver` and `monitor` pin-level sampling/driving logic
     - **Read-only inspection only:** `scoreboard/`, `assertions/`, `coverage/`

3. **Apply Setter-side updates cleanly:**
   - Update interfaces, TB bindings, sequence items, drivers, and monitors in `setter/` (or non-Referee TB paths).
   - Preserve exact clocking-block skews, reset defaults, and naming conventions (`*_i` / `*_o`, `vif.cb.*`).

4. **Compile-check with the deterministic simulator:**
   - Run your compile / elaboration step (`vcs -sverilog ...`, `xrun -compile ...`, `vlog ...`, or `verilator --lint-only`) — submit via `bsub` / Slurm if on a corporate LSF farm — and fix any elaboration/width warnings.

5. **Deliver a Handoff Report:**
   - Summary of updated Setter/UVM files and compile verification result.
   - **Action Required (Human Referee Review):** Exact list of impacted lines in `scoreboard/`, `assertions/`, and `coverage/` that the human DV engineer should review and update.
   - Run `python3 scripts/check_referee.py` to prove Referee files are untouched.
