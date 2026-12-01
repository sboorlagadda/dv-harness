# Contributing to `dv-harness`

Contributions from ASIC and FPGA verification engineers are warmly welcome!

## High-Value Contributions

1. **New IP-Safe Sandbox Blocks (`sandbox/<block>/`):**
   - Self-contained, clean open-source RTL (e.g., AXI4-Lite slave, APB CSR block, SPI controller, async CDC FIFO) with an optional `BUG_INJECT` mode, Referee scoreboard/assertions/coverage, and cocotb Setter tests.
2. **Composable DV Skills (`.claude/skills/<skill-name>/SKILL.md`):**
   - E.g., UVM agent port-sync, Portable Stimulus (PSS) scenario drafting, CDC constraint auditing, or SystemRDL register test generation.
3. **Log Triage Parsers (`scripts/triage_logs.py`):**
   - Additional patterns for VCS, Questa, Xcelium, Riviera-PRO, JasperGold, or VC Formal error formats (with anonymized synthetic unit tests in `tests/`).
4. **Guardrail & SVA Linter Improvements (`.claude/hooks/`):**
   - Sharper detection of vacuous SVA patterns, over-constrained formal assumptions, or tool-specific Referee protection adapters.

## Contribution Rules

- **IP Safety First:** Never submit proprietary RTL, logs, signal hierarchies, or register specs. All examples and test fixtures must be 100% original or permissively licensed open-source hardware.
- **Respect Setter vs. Referee:** Every sandbox block must cleanly separate read-only `referee/` assets from agent-writable `setter/` assets, and every SVA file must include companion `cover` witnesses.
- **Run Tests Before Submitting:**
  ```bash
  python3 -m unittest discover -s tests -v
  python3 scripts/check_referee.py
  ```
