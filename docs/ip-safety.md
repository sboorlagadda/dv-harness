# Corporate IP Safety & Sandbox-to-Workstation Checklist

Silicon IP is among the highest-value proprietary assets in engineering. Never compromise employer IP while learning agentic DV workflows.

## Hard Rules (Zero Exceptions)

1. **Never send proprietary data to public cloud models or unapproved endpoints:**
   - No proprietary RTL (`.sv`, `.v`, `.vhd`), netlists, or gate-level dumps
   - No internal register maps (SystemRDL / IP-XACT / spreadsheets) or microarchitecture specs
   - No corporate regression logs, hierarchy paths, or waveform dumps (`.vcd`, `.fst`, `.fsdb`)
2. **Keep local experimentation 100% open-source:**
   - Use `sandbox/fifo_sync/` in this repo or public open-source IP (e.g., [OpenTitan](https://github.com/lowRISC/opentitan) blocks like `prim_fifo_sync` or `uart`, or small RISC-V peripherals) to refine prompts, hooks, and skills.
3. **Inspect every MCP server before running it on proprietary IP:**
   - Ensure the MCP server executes **100% locally** via stdio or internal corporate network with zero telemetry or outbound HTTP calls.

## Phased Rollout on Approved Corporate Infrastructure

Once you have validated your skills and hooks on open-source IP, port them internally in order of lowest risk / highest ROI:

### Phase 1: Read-Only Triage & Analysis on Corporate Linux/LSF (Day 1 Win)
- Copy `AGENTS.md`, `.claude/`, and `scripts/` onto your corporate Linux/SSH/tmux workspace (zero Docker, zero VS Code, zero `pip` installs — pure Python 3 stdlib).
- Run `scripts/triage_logs.py` + `/regression-triage` against nightly VCS, Xcelium, Questa, JasperGold, or UVM regression logs using your internal VPC / on-prem LLM gateway.
- Purely read-only over simulation logs; zero RTL or testbench mutation risk.
- Immediate hours saved collapsing hundreds of noisy failures into ~5 representative seeds.

### Phase 2: Local Compiler & Waveform Grounding
- Attach **AMIQ DVT MCP Server** (runs locally inside your corporate network against your compiled SV/UVM/PSS workspace) and a locally compiled **`waveform-mcp`** binary.
- Use `/waveform-debug` to accelerate root-cause analysis on representative failing seeds.

### Phase 3: Setter-Only Drafting with Mandatory Human Promotion
- Enable `dv-harness` hooks (`protect_referee.py` + `check_sva_hygiene.py`) on a single self-contained IP block (FIFO, DMA channel, AXI4-Lite peripheral).
- Restrict agent writes to `setter/` (`drafts/`, `sequences/`, `tests/`).
- Require formal witness verification (`cover property`) + human review before promoting any candidate SVA into `referee/assertions/`.
- Wire `python3 scripts/check_referee.py` into CI so automated agent branches can never silently touch Referee files.
