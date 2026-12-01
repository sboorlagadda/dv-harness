# CLAUDE.md

Read and follow [AGENTS.md](./AGENTS.md) for the complete **Setter vs. Referee** verification contract, SVA guardrails, and reporting format.

## Claude Code Harness Enforcement

This repository configures Claude Code hooks in `.claude/settings.json`:

1. **`PreToolUse` Referee Guard (`.claude/hooks/protect_referee.py`):**
   - Mechanically **blocks** `Edit`, `Write`, `MultiEdit`, `NotebookEdit`, and file-writing `Bash` commands targeting protected Referee paths (`referee/`, `scoreboard/`, `assertions/`, `coverage/`, `spec/`).
   - If a task genuinely requires updating a Referee file (e.g., promoting a human-reviewed assertion from `setter/drafts/`), ask the human engineer to review and apply it—or explicitly run with `DV_HARNESS_ALLOW_REFEREE_EDIT=1`.

2. **`PostToolUse` SVA Hygiene Linter (`.claude/hooks/check_sva_hygiene.py`):**
   - Automatically inspects edited `.sv` / `.svh` files for common LLM assertion traps (missing `cover property` witnesses, `disable iff (1)`, unclocked `assert property`).

## Installed Skills & MCP Servers

- **Skills:** Invoke directly from `.claude/skills/`:
  - `/regression-triage`, `/uvm-port-sync`, `/spec-to-sva`, `/cocotb-bench`, `/formal-prove`, `/waveform-debug`, `/coverage-closure`
- **MCP Servers:** Copy `.mcp.json.example` to `.mcp.json` (or see `mcp/README.md`) to attach `naja-scope` (elaborated RTL hierarchy) and `waveform-mcp` (VCD/FST waveform queries).

## Quick Verification Commands

```bash
# Run the sandbox simulation (clean vs. bug-injected)
make -C sandbox/fifo_sync sim
make -C sandbox/fifo_sync sim-buggy

# Run SymbiYosys formal BMC + cover witness proof
make -C sandbox/fifo_sync formal

# Cluster sample overnight regression logs deterministically
python3 scripts/triage_logs.py sandbox/sample_logs/regression_2026_11_30

# Verify Referee integrity and SVA hygiene
python3 scripts/check_referee.py
```
