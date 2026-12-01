---
name: formal-prove
description: Run SymbiYosys formal verification (BMC, prove, and cover witness modes) and translate counterexample traces into cycle-by-cycle root-cause explanations.
---

# Skill: Closed-Loop Formal Verification (SymbiYosys)

Use this skill to prove hardware safety invariants with SymbiYosys (`sby`), verify non-vacuity via `cover` witnesses, and explain formal counterexamples (CEX) clearly.

## Guardrails

- Never weaken `assume` constraints to hide a real RTL bug (over-constraining formal inputs is the #1 source of false sign-off).
- Always run **both** safety (`bmc` / `prove`) **and** reachability (`cover`) tasks. An assertion that passes `bmc` while its `cover` witness fails is vacuously true and invalid.
- Never edit `referee/assertions/` directly; draft experimental properties in `setter/drafts/`.

## Workflow

1. **Execute formal tasks:**
   - Run the project's formal target (e.g., `make -C sandbox/fifo_sync formal` or `sby -f <file>.sby`).
   - Verify both `bmc` (bounded model check) and `cover` tasks execute and check their status independently.

2. **Analyze Counterexamples (CEX) on failure:**
   - Locate the generated `.vcd` trace (e.g., `*_bmc/engine_0/trace.vcd`).
   - Use `waveform-mcp` (or `mcp-vcd`) to inspect the trace from reset through the failing cycle:
     - List the exact stimulus sequence that drove the DUT into the illegal state.
     - Identify the failing assertion name and exact cycle index.
     - Trace backward through the logic cone (`naja-scope` MCP) to isolate the root cause in RTL vs. an invalid assumption.

3. **Verify `cover` Witnesses on pass:**
   - Confirm every `cover` statement reached `PASS` and inspect witness cycle depths to ensure interesting states (e.g., full, wrap-around, simultaneous push+pop) were genuinely exercised.

4. **Report Findings:**
   - Table of tasks (`bmc`, `cover`, `prove`), depths, solver engine, status, and trace paths.
   - Plain-English cycle-by-cycle walkthrough of any CEX or key witness.
