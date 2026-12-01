---
name: coverage-closure
description: Analyze functional, line, and toggle coverage holes and write targeted stimulus sequences to hit uncovered bins without modifying Referee covergroups.
---

# Skill: Coverage Closure (Without Falling for the 100% Illusion)

Use this skill to inspect uncovered bins (0%-hit functional coverpoints, cross bins, or RTL toggle/line holes) and generate targeted stimulus sequences in `setter/sequences/`.

## Guardrails

- **Never delete, merge, or relax bins** in `referee/coverage/` to inflate coverage percentages.
- **Watch out for the 100% coverage illusion:** Hitting 100% of existing bins only verifies scenarios the engineer remembered to write. Always flag missing corner cases you notice in the spec or RTL as *proposals* for the human engineer.

## Workflow

1. **Parse the coverage report:**
   - Run simulation with coverage reporting enabled (e.g., `make -C sandbox/fifo_sync sim` or Verilator coverage / UCDB summary).
   - List all 0%-hit or under-hit bins with their exact trigger conditions.

2. **Check reachability first:**
   - Before writing complex random constraints, verify from the RTL and spec whether each uncovered bin is actually reachable (not dead code or an illegal protocol combination).
   - If a bin appears unreachable, prove or explain why instead of burning cycles trying to hit it.

3. **Author targeted sequences in `setter/sequences/`:**
   - Write clean, deterministic or directed-random sequences designed specifically to steer the DUT into the uncovered states (e.g., wrap-around pointers while full, simultaneous push+pop at boundary depth, reset during active traffic).
   - Wire the new sequence into `setter/tests/` without breaking existing tests.

4. **Verify closure and audit blind spots:**
   - Re-run the test suite and report **before vs. after** coverage metrics.
   - Add a **"Potential Covergroup Blind Spots"** section suggesting any spec corner cases not currently tracked in `referee/coverage/`.
   - Run `python3 scripts/check_referee.py` to prove `referee/coverage/` is untouched.
