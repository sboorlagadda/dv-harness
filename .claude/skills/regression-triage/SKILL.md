---
name: regression-triage
description: Cluster failing overnight regression logs (UVM_ERROR, UVM_FATAL, SVA, cocotb, or Verilator) into distinct root-cause buckets with one representative seed per bucket.
---

# Skill: Overnight Regression Triage

Use this skill when given a directory of failing simulation logs (e.g., `sandbox/sample_logs/regression_2026_11_30/` or an overnight regression dump) so the DV engineer opens **one representative seed per root cause** instead of sifting through hundreds of noisy logs.

## Workflow

1. **Run the deterministic pre-processor first (do NOT read 100 raw logs into context):**
   ```bash
   python3 scripts/triage_logs.py <log_directory>
   ```
   Use `--json` if you need structured output for deeper grouping.

2. **Inspect one representative log per bucket:**
   - Open only the first (or shortest/earliest-failing) representative log in each bucket.
   - Extract:
     - First triggering error / assertion / scoreboard mismatch (ignore cascading downstream timeouts caused by the first failure)
     - Failing timestamp / cycle
     - Seed, test name, and build configuration / defines
     - Module / hierarchy path involved

3. **Merge or split buckets intelligently:**
   - Merge buckets if two different error signatures are downstream symptoms of the same primary root cause (e.g., an assertion fires at `t=420ns` and causes a scoreboard drain timeout at `t=5000ns`).
   - Split a generic bucket (like `TIMEOUT` or `SCOREBOARD_MISMATCH`) if logs fail at completely different phases or RTL blocks.

4. **Produce a concise Triage Report:**
   - **Executive Summary Table:** Bucket ID, Failure Count, % of Failures, Primary Signature, Suspected Area (`RTL` / `Testbench` / `Env`), Representative Seed + Repro Command.
   - **Per-Bucket Analysis:** First-failure excerpt (3–8 lines), hypothesis, and exact next debug action (e.g., *"Open seed 1042 waveform at `t=420ns` with `/waveform-debug` on `u_fifo.full`"*).
   - **Referee Reminder:** Never propose silencing an assertion or scoreboard check as a fix.
