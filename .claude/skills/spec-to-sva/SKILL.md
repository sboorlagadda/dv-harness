---
name: spec-to-sva
description: Translate hardware specifications (Markdown, register tables, or SystemRDL) into multi-candidate SystemVerilog Assertions (SVA) with companion cover witnesses in setter/drafts/.
---

# Skill: Spec-to-SVA (Multi-Candidate Formal-Filtered Drafting)

Never trust "it compiles" on AI-generated SVA. Roughly half of LLM-generated assertions that compile are functionally wrong or **vacuously true**. Multi-candidate generation + formal/sim witness filtering raises accuracy dramatically.

## Guardrails

- **Always write drafts to `setter/drafts/`** (never directly into `referee/assertions/`).
- **Every `assert property` MUST have a companion `cover property` witness** proving the antecedent and consequent are reachable.
- **Never emit** `disable iff (1'b1)`, unclocked concurrent properties, or tautological consequents.

## Workflow

1. **Extract atomic invariants from the spec:**
   - Read the target spec (`spec/*.md`, `spec/*.rdl`, or register tables) and list each requirement with a stable ID (e.g., `REQ-01: No write when full unless simultaneous read is permitted`, `REQ-02: Reset clears count and asserts empty`).
   - For SystemRDL / register specs, capture: reset values, access policies (`rw`, `ro`, `w1c`, `rw1s`), reserved bit behavior, and read/write side effects.

2. **Ground signal names in RTL:**
   - Use `naja-scope` MCP (or read the RTL module header) to verify exact port names, polarities (`rst_n` active-low vs. `rst` active-high), widths, and clock domains. Never invent signal names.

3. **Draft 5 candidate properties per non-trivial invariant:**
   - Write candidates into `setter/drafts/<block>_sva_candidates.sv` with distinct temporal formulations where applicable (e.g., combinational invariant vs. `$past()` transition vs. implication `|->` / `|=>`).
   - Pair every candidate with a matching `cover property` witness labeled `c_<prop_name>`.

4. **Filter candidates with a deterministic Referee:**
   - Run SymbiYosys (`sby`) in both `bmc` and `cover` modes (or compile and run in Verilator/simulator).
   - Eliminate any candidate that:
     - Fails to compile
     - Fails `bmc` on clean RTL due to a malformed property (verify carefully that it's a property mistake, not a real RTL bug!)
     - Fails `cover` (vacuously true — antecedent is unreachable!)

5. **Deliver a Human Review Packet:**
   - Summarize the winning candidate per requirement, explain why rejected candidates failed, cite the exact `cover` witness cycle count, and ask the human engineer to review before promoting into `referee/assertions/`.
