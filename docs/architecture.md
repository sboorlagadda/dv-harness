# Architecture: Mapping Software Agent Harnesses to ASIC DV

Modern software AI engineering workflows (popularized by practitioners like Matt Pocock, Addy Osmani, Dex Horthy, poteto, and Mario Zechner) converge on a few core principles: **context engineering**, **deterministic backpressure**, **mechanical hooks over prompt wishes**, **composable skills**, and **spec-driven verification**.

`dv-harness` translates each of those software harness primitives directly into ASIC Design Verification:

| Software Agent Pattern | ASIC DV Equivalent in `dv-harness` | Where It Lives |
| :--- | :--- | :--- |
| **Test-Driven Backpressure (TDD)** | **Setter vs. Referee:** Simulator, formal solver, scoreboard, validated SVA, and coverage DB act as an immutable Referee | `AGENTS.md`, `sandbox/fifo_sync/referee/` |
| **Mechanical Guardrails (Hooks > Prompts)** | `PreToolUse` hook physically blocks edits/shell writes to `referee/`, `scoreboard/`, `assertions/`, `coverage/`, `spec/`; `PostToolUse` hook lints SVA for missing `cover` witnesses | `.claude/settings.json`, `.claude/hooks/`, `scripts/check_referee.py` |
| **Context Engineering (Minimal Context, Tool Grounding)** | Never dump 50k lines of RTL or text-converted VCDs into context. Use `naja-scope` / AMIQ DVT MCP for elaborated hierarchy + `waveform-mcp` for cycle-accurate wave queries | `.mcp.json.example`, `mcp/` |
| **Composable Skills / Playbooks** | Focused, repeatable DV workflows: overnight log triage, multi-candidate Spec-to-SVA, `cocotb` stimulus, SymbiYosys formal proofs, waveform backward tracing, coverage closure | `.claude/skills/` |
| **Deterministic Pre-Processing** | Cluster 400 noisy UVM/SVA logs in Python before an LLM ever reads a single line, so the model inspects 4 representative seeds instead of drowning in log noise | `scripts/triage_logs.py` |
| **Spec-Driven Development** | Treat Markdown specs + SystemRDL register maps as immutable Referee inputs; stage AI-drafted assertions in `setter/drafts/` until formally witness-verified and human-promoted | `sandbox/fifo_sync/spec/`, `sandbox/fifo_sync/setter/drafts/` |

## Why Prompt-Only Rules Fail in DV

If you only write *"please do not modify `assertions/` or `scoreboard/`"* in a prompt:
1. During long multi-turn debug loops, context compaction or strong reward pressure to make `make sim` return exit code `0` can cause an agent to relax a check, comment out an assertion, or add `disable iff (1'b1)`.
2. In ASIC sign-off, a silently weakened checker is worse than a failing regression—it creates a **false green** that can survive until tape-out.

`dv-harness` layers **three lines of defense**:
1. **Contract (`AGENTS.md` + `.cursor/rules/`):** Clear mental model of Setter vs. Referee.
2. **Runtime Interception (`.claude/hooks/protect_referee.py`):** Blocks file writes and mutating shell commands before disk is touched.
3. **CI / Git Verification (`scripts/check_referee.py`):** Verifies zero Referee diffs against `git HEAD` and audits SVA hygiene before any branch is merged.
