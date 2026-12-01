# Hardware Agent MCP Server Templates

Attaching **Model Context Protocol (MCP)** servers gives your coding agent direct, structured access to elaborated RTL hierarchies, waveform databases, and EDA tools instead of stuffing raw RTL or text-converted waves into the context window.

## 1. Local Open-Source Stack (IP-Safe Sandbox)

Copy `.mcp.json.example` (or `mcp/local-opensource.mcp.json`) to `.mcp.json` at the repo root:

```bash
cp .mcp.json.example .mcp.json
```

Or register servers directly in Claude Code:

```bash
# 1. Elaborated RTL hierarchy & fan-in/fan-out cone navigation (keplertech/naja-scope)
claude mcp add --scope project naja-scope -- uvx naja-scope

# 2. Cycle-accurate VCD/FST waveform queries built on Rust wellen (jiegec/waveform-mcp)
cargo install --git https://github.com/jiegec/waveform-mcp
claude mcp add --scope project waveform-mcp -- waveform-mcp
```

You can also run the guided installer:

```bash
bash scripts/install_mcp.sh
```

### Optional Open-Source Additions
- **`SeanMcLoughlin/mcp-vcd`:** Lightweight Python MCP server for querying `.vcd` signal transitions by timestamp range.
- **`ssql2014/mcp4eda`:** Collection of EDA MCP servers (Verilator, Verible lint/format, GTKWave, formal/sim wrappers).
- **`codejunkie99/Gateflow-Plugin`:** Claude Code plugin providing `/gf-formal` and `/gf-cocotb` closed-loop hardware verification workflows.
- **`tusharpathaknyu/UVMForge` / `rpjayaraman/RTL2UVM`:** Generate UVM 1.2 agent/env scaffolding and protocol assertions from RTL + SystemRDL / IP-XACT (supports local Ollama models).

## 2. Enterprise / Air-Gapped Stack (Corporate Linux Farms: SSH, LSF, Vim/Emacs/DVT)

Most corporate ASIC DV teams work on **headless Linux compute farms** (RHEL/Rocky/SLES via SSH/tmux/VNC + LSF `bsub` or Slurm) with no Docker and no public cloud IDE access. Every core hook and script in `dv-harness` runs with **Python 3 stdlib only** on those machines.

Never connect proprietary RTL or register maps to public cloud APIs. Use `mcp/enterprise-airgapped.mcp.json` as a starting template on your approved internal workstation/VPC:

- **AMIQ DVT MCP Server:** Exposes DVT's live incremental SystemVerilog, UVM, VHDL, `e`, and PSS compiler database directly to your local/VPC terminal agent with zero outbound IP exposure.
- **Waveforms (`.fsdb` / `.shm` / `.wlf` vs. `.vcd` / `.fst`):** Compile `waveform-mcp` once inside your corporate network for fast local VCD/FST inspection. When debugging corporate Verdi `.fsdb`, Xcelium `.shm`, or Questa `.wlf` dumps, extract only a **narrow failure window** (`[T_fail - 200 cycles, T_fail + 20 cycles]`) to VCD/FST (e.g., `fsdb2vcd` -> `vcd2fst`), or attach your vendor's local debug bridge.
- **Approved LLM Gateway:** Point your CLI agent (Claude Code, Codex CLI, OpenCode, or internal wrapper) to your organization's internal Bedrock, Vertex AI VPC, Azure Private Endpoint, or on-prem vLLM/Ollama inference server.
