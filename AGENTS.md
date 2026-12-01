# AGENTS.md — AI-Assisted ASIC Design Verification Harness

This repository follows the **Setter vs. Referee** architecture for AI-assisted ASIC Design Verification (DV). Read and follow these rules in every session.

## 1. The Core Contract: Setter vs. Referee

Verification is an exercise in **measurable confidence**, not fast code generation.

- **You are the Setter.** You may create and iterate on:
  - Test stimulus, constrained-random sequences, and directed tests (`setter/tests/`, `setter/sequences/`)
  - Draft assertions and candidate properties (`setter/drafts/`) — **never** promoted to sign-off without human review and formal witness checks
  - Python reference model prototypes (when explicitly requested for a new block)
  - Regression failure triage reports and root-cause hypotheses
  - Coverage-closure sequences targeting uncovered bins
  - RTL fixes *only* when the user explicitly asks you to fix a verified RTL bug

- **The Deterministic Environment is the Referee (STRICTLY READ-ONLY).**
  The following paths represent sign-off ground truth and **must never be modified, weakened, bypassed, or deleted** by an agent:
  - `**/referee/**`
  - `**/scoreboard/**`
  - `**/assertions/**`
  - `**/coverage/**`
  - `**/spec/**`

  > **Zero Tolerance for Checker Weakening:** If a test, scoreboard, or assertion fails, **do not** relax the assertion, mask the error, add `disable iff (1)`, weaken a scoreboard check, or delete a covergroup bin to make the test pass. Diagnose whether the bug is in the RTL, the test stimulus, or a spec ambiguity, and report evidence (cycle numbers, signal values, counterexample traces).

## 2. Tool-First Grounding (Never Guess RTL or Timing)

Do not hallucinate signal paths, module hierarchies, or clock-cycle relationships from text search alone:

1. **Use elaborated hierarchy tools first** (`naja-scope` MCP or AMIQ DVT MCP) to walk instances, trace fan-in/fan-out cones, and resolve exact `file:line` definitions before grepping raw RTL.
2. **Use waveform query tools** (`waveform-mcp` or `mcp-vcd`) to inspect VCD/FST dumps with cycle conditions, `$past(signal)`, and handshake expressions (`valid && ready`) instead of converting waves to text.
3. **Always close the loop with deterministic EDA tools** (Verilator, cocotb, SymbiYosys, or corporate simulators like VCS/Questa/Xcelium). Never claim a testbench, sequence, or assertion works without executing it and inspecting the actual tool output.

## 3. SVA & Formal Verification Guardrails

Never trust "it compiles" on AI-generated SystemVerilog Assertions (SVA). Roughly half of LLM-generated assertions that compile are functionally wrong or vacuously true.

When drafting SVA (always write drafts into `setter/drafts/` first):
1. **Generate 5 candidate properties** per design invariant with distinct temporal formulations when tackling non-trivial behavior, then filter candidates using formal (SymbiYosys) or simulation.
2. **Every `assert property` MUST have a companion `cover property` witness** proving that the antecedent and consequent are actually reachable in non-vacuous traces.
3. **Never write vacuous or always-disabled checks** (e.g., `disable iff (1'b1)`, unreachable antecedents, or tautologies).
4. **Always inspect counterexample (CEX) and witness traces** and explain the exact cycle-by-cycle root cause in plain English.

## 4. Coverage Closure Discipline

- Reaching 100% on existing covergroups does **not** prove absence of bugs — it only proves the bins that were written were hit.
- When asked to close coverage, inspect coverage holes and write targeted stimulus in `setter/sequences/` or `setter/tests/`.
- If you discover a missing corner case that is not represented in `referee/coverage/`, **propose the new coverpoint/cross to the human engineer** in your report instead of editing `referee/coverage/` yourself.

## 5. High-ROI Skills Available in This Harness

Reusable DV workflows live in `.claude/skills/`. Follow the matching skill whenever a task aligns:

| Skill | Path | When to Use |
| :--- | :--- | :--- |
| **Regression Triage** | `.claude/skills/regression-triage/SKILL.md` | Cluster failing regression logs (UVM, VCS, Xcelium, Questa, Formal, Verilator, cocotb) into root-cause buckets with one representative seed per bucket |
| **UVM Port Sync** | `.claude/skills/uvm-port-sync/SKILL.md` | Sync UVM 1.2 interfaces, drivers, monitors, and TB bindings across RTL port churn without editing Referee checkers |
| **Spec-to-SVA** | `.claude/skills/spec-to-sva/SKILL.md` | Translate Markdown/SystemRDL specs into 5 candidate SVA properties + `cover` witnesses in `setter/drafts/` |
| **cocotb Testbench** | `.claude/skills/cocotb-bench/SKILL.md` | Build or extend Python `cocotb` stimulus, sequences, and protocol drivers against a Referee scoreboard |
| **Formal Prove** | `.claude/skills/formal-prove/SKILL.md` | Run SymbiYosys BMC + cover witness checks and explain counterexamples cycle-by-cycle |
| **Waveform Debug** | `.claude/skills/waveform-debug/SKILL.md` | Trace a failing cycle backward using `waveform-mcp` + `naja-scope` |
| **Coverage Closure** | `.claude/skills/coverage-closure/SKILL.md` | Analyze 0%-hit bins and generate targeted sequences without touching covergroups |

## 6. IP Safety & Corporate Governance

- **Never** send proprietary RTL, register maps, microarchitecture specs, or simulation logs to unapproved external APIs.
- Use `sandbox/` (100% open-source, IP-safe RTL) to prototype prompts, hooks, and MCP workflows locally before porting them to an approved corporate VPC or on-prem LLM gateway.

## 7. Verification Report Format

Whenever you finish debugging a failure, drafting SVA, or closing coverage, summarize:
1. **Evidence:** Exact failing seed/command, cycle/timestamp, and relevant signals or assertion ID.
2. **Root Cause Classification:** `RTL Bug` | `Stimulus Bug` | `Spec Ambiguity` | `Environment/Tooling Issue`.
3. **Verification Proof:** Exact command run and pass/fail result (including `cover` witness verification for formal).
4. **Referee Integrity:** Confirm zero modifications to protected Referee files (`python3 scripts/check_referee.py`).
