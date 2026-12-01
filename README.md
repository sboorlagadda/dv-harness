# dv-harness

**An open-source AI agent harness for ASIC Design Verification (DV), built around the _Setter vs. Referee_ architecture.**

Applying AI to ASIC Design Verification works only when the agent is grounded in **closed-loop EDA tools** rather than raw text generation. Out-of-the-box coding agents struggle with parameterized SystemVerilog hierarchies, UVM macro indirection, concurrent clocking semantics, and multi-gigabyte binary waveforms. Worse, without mechanical guardrails, an autonomous agent tasked with fixing a failing regression will happily weaken a checker or delete an assertion just to make the test pass.

`dv-harness` gives any verification engineer a **clone-and-run setup**—with mechanical Referee protection hooks, composable DV skills, hardware MCP templates, and an optional IP-safe local sandbox—built to run cleanly in a **headless Linux SSH/tmux session** (Vim, Emacs, DVT, VCS/Xcelium/Questa/LSF) as well as **Claude Code**, **Cursor**, or any **`AGENTS.md`**-compatible agent.

---

## The Architecture: Setter vs. Referee

```mermaid
flowchart LR
    subgraph SETTER["AI Agent (Setter — Writable)"]
        A[Stimulus & Sequences]
        B[Draft SVAs & Ref Models]
        C[Regression Triage]
        D[Coverage Closure]
    end

    subgraph GUARD["Mechanical Guardrails"]
        H["PreToolUse Hook\n(Blocks Referee Edits)"]
        L["PostToolUse Hook\n(SVA Witness & Vacuity Lint)"]
    end

    subgraph REFEREE["Deterministic Environment (Referee — STRICTLY READ-ONLY)"]
        R1["Simulator (Verilator / VCS / Xcelium / Questa)"]
        R2["Formal Solver (SymbiYosys / Jasper / VC Formal)"]
        R3["Scoreboard & Golden Models"]
        R4["Validated SVA & Coverage DB"]
    end

    subgraph MCP["Hardware MCP Grounding"]
        M1["naja-scope / AMIQ DVT MCP\n(Elaborated Hierarchy & Cones)"]
        M2["waveform-mcp / mcp-vcd\n(Cycle-Accurate VCD/FST Queries)"]
    end

    SETTER --> GUARD
    GUARD -->|"Writes allowed only in setter/"| SETTER
    GUARD -.->|"Read-only execution"| REFEREE
    REFEREE -->|"Pass / Fail / CEX / Coverage Holes"| SETTER
    MCP -->|"Exact Signals, Cones & Cycles"| SETTER
```

- **The AI Agent is the Setter:** Drafts test stimulus, translates register specs into candidate assertions (`setter/drafts/`), writes Python `cocotb` testbenches, clusters overnight regression failures, and proposes sequences for uncovered bins.
- **Your Deterministic Environment is the Referee (Read-Only):** Your simulator, formal solver, scoreboard, validated SystemVerilog Assertions (SVA), specs, and coverage database remain **strictly read-only** to the agent—enforced mechanically via hooks and git checks, not just polite prompts.

---

## Quick Start: Two Paths (Work Farm vs. Personal Sandbox)

### Path A: Corporate Linux / SSH / LSF (No Docker, No VS Code, Zero `pip`)
Every core guardrail, hook, skill, and script in `dv-harness` uses **100% Python 3 standard library only**—designed for locked-down corporate RHEL/Rocky/SLES compute farms where you work over SSH/tmux with Vim, Emacs, AMIQ DVT, VCS/Xcelium/Questa, JasperGold/VC Formal, and LSF (`bsub`)/Slurm:

```bash
git clone https://github.com/sboorlagadda/dv-harness.git
cd dv-harness

# 1. Verify Referee integrity and SVA hygiene (Python 3 stdlib only)
python3 scripts/check_referee.py

# 2. Cluster overnight UVM/VCS/Xcelium/Questa/SVA/Formal logs into root-cause buckets
python3 scripts/triage_logs.py sandbox/sample_logs/regression_2026_11_30

# 3. Run the harness test suite (tests Referee hooks, SVA linter, commercial & UVM log triage)
python3 -m unittest discover -s tests -v
```

To adopt in an internal corporate project (on your company's approved internal VPC / on-prem LLM gateway), copy `AGENTS.md`, `CLAUDE.md`, `.claude/`, and `scripts/` into your verification repo—no Docker or third-party Python packages required.

### Path B: Personal Laptop IP-Safe Sandbox (Optional Docker / Dev Container)
Never experiment with employer RTL on personal machines or cloud models. If you want to test the full closed-loop simulation + formal flow at home without commercial EDA licenses, use the included open-source sandbox (`Verilator` + `cocotb` + `SymbiYosys` + `Z3`) via Docker, `.devcontainer/`, or native Linux/macOS packages:

```bash
# Option 1: Run locally via Docker (no host EDA installs required)
docker build -t dv-harness -f .devcontainer/Dockerfile .
docker run --rm -v "$PWD:/workspace" dv-harness bash -lc '
  make -C sandbox/fifo_sync sim-verify     # Clean RTL: passes all cocotb tests + coverage report
  make -C sandbox/fifo_sync formal         # SymbiYosys BMC proofs + 7 cover witnesses pass
'

# Option 2: Run directly if Verilator, cocotb, and SymbiYosys are installed locally
make -C sandbox/fifo_sync sim-verify
make -C sandbox/fifo_sync sim-buggy        # Injects simultaneous push+pop bug -> Referee catches it
make -C sandbox/fifo_sync formal
make -C sandbox/fifo_sync formal-buggy     # Generates 4-step formal CEX trace.vcd
```

### Attach Hardware MCP Servers (Elaborated Hierarchy + Waveforms)

```bash
# Personal/open-source sandbox (VCD/FST + naja-scope)
bash scripts/install_mcp.sh

# Or register directly in Claude Code:
claude mcp add --scope project naja-scope -- uvx naja-scope
cargo install --git https://github.com/jiegec/waveform-mcp
claude mcp add --scope project waveform-mcp -- waveform-mcp
```

> **Note on commercial waveform formats:** `waveform-mcp` and `mcp-vcd` query open-source `.vcd` and `.fst` directly. For corporate Verdi **`.fsdb`**, Xcelium **`.shm`**, or Questa **`.wlf`** dumps, see [`.claude/skills/waveform-debug/SKILL.md`](./.claude/skills/waveform-debug/SKILL.md) and [mcp/README.md](./mcp/README.md) for narrow-window extraction patterns and enterprise **AMIQ DVT MCP Server** setup.

---

## What's Inside

| Component | Path | Purpose |
| :--- | :--- | :--- |
| **Universal Agent Contract** | [`AGENTS.md`](./AGENTS.md), [`CLAUDE.md`](./CLAUDE.md) | Setter vs. Referee rules, SVA guardrails, tool-first grounding, verification report format |
| **Mechanical Hooks** | [`.claude/settings.json`](./.claude/settings.json), [`.claude/hooks/`](./.claude/hooks/) | `PreToolUse` hard-blocks edits/writes/mutating shell commands targeting `referee/`, `scoreboard/`, `assertions/`, `coverage/`, `spec/`; `PostToolUse` flags missing `cover` witnesses & vacuous SVA |
| **Cursor Rules** | [`.cursor/rules/`](./.cursor/rules/) | Scoped `.mdc` rules for Setter/Referee, SVA guardrails, cocotb conventions, and IP safety |
| **Composable DV Skills** | [`.claude/skills/`](./.claude/skills/) | 7 ready-to-use workflows: `regression-triage`, `spec-to-sva`, `uvm-port-sync`, `cocotb-bench`, `formal-prove`, `waveform-debug`, `coverage-closure` |
| **Deterministic Utilities** | [`scripts/`](./scripts/) | Zero-dependency Python 3 stdlib: `triage_logs.py` (UVM/VCS/Xcelium/Questa/SVA/Formal/cocotb clustering), `check_referee.py` (CI/pre-commit Referee & SVA checker), `install_mcp.sh` |
| **MCP Templates** | [`mcp/`](./mcp/), [`.mcp.json.example`](./.mcp.json.example) | Ready-to-use configs for `naja-scope`, `waveform-mcp`, `mcp-vcd`, and enterprise `AMIQ DVT MCP` |
| **IP-Safe Sandbox** | [`sandbox/fifo_sync/`](./sandbox/fifo_sync/), [`sandbox/sample_logs/`](./sandbox/sample_logs/) | Parameterized FWFT sync FIFO with `BUG_INJECT`, SystemRDL register map, Referee scoreboard/coverage/SymbiYosys SVA, cocotb bench, and 24 sample overnight logs |
| **Dev Container** | [`.devcontainer/`](./.devcontainer/) | One-click Ubuntu 24.04 container with Verilator, Icarus Verilog, Yosys, SymbiYosys, Z3, cocotb, and `uv` |

---

## Composable DV Skills

Invoke directly as slash commands in Claude Code (or reference the skill file from Cursor / Codex / OpenCode):

- **`/regression-triage`** — Runs `scripts/triage_logs.py` (supports UVM, VCS, Xcelium, Questa, JasperGold/VC Formal, Verilator, and cocotb) and collapses hundreds of noisy failing regression logs into distinct root-cause buckets with one earliest-failing seed per bucket.
- **`/uvm-port-sync`** — Keeps UVM 1.2 interfaces, drivers, monitors, sequence items, and TB bindings synced across RTL port churn while keeping `scoreboard/`, `assertions/`, and `coverage/` strictly read-only for human review.
- **`/spec-to-sva`** — Reads Markdown specs or SystemRDL (`fifo_regs.rdl`) and drafts **5 candidate SVA properties per invariant** + companion `cover property` witnesses into `setter/drafts/` for formal filtering.
- **`/cocotb-bench`** — Scaffolds or extends Python `cocotb` stimulus sequences against a read-only Referee scoreboard and coverage collector.
- **`/formal-prove`** — Runs SymbiYosys `bmc` + `cover` tasks and translates formal counterexample traces into cycle-by-cycle root-cause explanations.
- **`/waveform-debug`** — Uses `waveform-mcp` + `naja-scope` to trace backward from a failing output cycle to the exact divergence cycle without converting waves to text.
- **`/coverage-closure`** — Inspects 0%-hit functional/line/toggle bins, authors targeted sequences in `setter/sequences/`, and flags potential covergroup blind spots without editing `referee/coverage/`.

---

## Field Guide & Documentation

- **[Complete AI Design Verification Field Guide](./docs/field-guide.md)** — The full research guide covering the Hardware Agent Stack, open-source showcases, High-ROI workflows vs. sign-off traps, and the 5-step sandbox-to-workstation ramp-up.
- **[Setter vs. Referee Architecture](./docs/architecture.md)** — How modern software agent harness patterns (context engineering, deterministic backpressure, hooks, skills) map to ASIC DV.
- **[Corporate IP Safety & Rollout Checklist](./docs/ip-safety.md)** — How to prototype safely on personal/open-source IP and port validated loops onto approved corporate VPCs / on-prem gateways.
- **[Practitioners, Papers & Reference Repos](./docs/practitioners.md)** — Curated hardware verification practitioners, NVIDIA/academic reference architectures, and benchmarks.

---

## Contributing

Contributions from ASIC/FPGA verification engineers are very welcome—especially new IP-safe sandbox blocks (APB/AXI4-Lite, SPI, OpenTitan wrappers), UVM/PSS skills, and simulator log parsers. See [CONTRIBUTING.md](./CONTRIBUTING.md).

## License

[MIT](./LICENSE)
