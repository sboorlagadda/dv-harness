# AI Design Verification (DV) Field Guide

Applying AI to ASIC Design Verification (DV) works only when the model is grounded in **closed-loop EDA tools** rather than raw text generation. Out-of-the-box coding agents struggle with parameterized SystemVerilog hierarchies, heavy UVM macro indirection, concurrent clocking semantics, and multi-gigabyte binary waveform dumps. Worse, without strict guardrails, an autonomous agent tasked with fixing a failing regression will happily weaken a checker or delete an assertion just to make the test pass.

Successful DV teams build around the **Setter vs. Referee** architecture:

- **The AI Agent is the Setter:** It drafts test stimulus, translates register specs into candidate assertions, builds Python reference models, clusters overnight regression failures, and proposes sequences for uncovered bins.
- **Your Deterministic Environment is the Referee:** Your simulator, formal solver, scoreboard, validated SystemVerilog Assertions (SVA), and coverage database remain **strictly read-only to the agent** and serve as the ground truth for sign-off.

| DV Bottleneck | Agent Tooling & Repositories | What It Gives the Verification Flow |
| :--- | :--- | :--- |
| **Elaborated RTL & UVM Navigation** | [`keplertech/naja-scope`](https://github.com/keplertech/naja-scope), **AMIQ DVT MCP Server** | Replaces brittle grep searches with true elaborated hierarchy walks, fan-in/fan-out cone tracing, and compiled UVM/SV semantic lookup. |
| **Gigabyte Binary Waveforms** | [`jiegec/waveform-mcp`](https://github.com/jiegec/waveform-mcp), [`SeanMcLoughlin/mcp-vcd`](https://github.com/SeanMcLoughlin/mcp-vcd) | Queries VCD/FST dumps directly using cycle conditions, `$past(signal)`, and handshake expressions without converting waves to text. |
| **Closed-Loop Sim & Formal Checks** | [`codejunkie99/Gateflow-Plugin`](https://github.com/codejunkie99/Gateflow-Plugin), [`ssql2014/mcp4eda`](https://github.com/ssql2014/mcp4eda) | Connects lint, Verilator/simulator execution, Python `cocotb` testbenches, and SymbiYosys formal proofs directly into the agent loop. |
| **UVM & Register Boilerplate** | [`tusharpathaknyu/UVMForge`](https://github.com/tusharpathaknyu/UVMForge), [`rpjayaraman/RTL2UVM`](https://github.com/rpjayaraman/RTL2UVM) | Parses RTL ports plus IP-XACT / SystemRDL specs to scaffold UVM 1.2 agents, protocol assertions, and coverage-closing sequences. |

---

## 1. The Hardware Agent Stack: MCP Servers & Skills

Attaching **Model Context Protocol (MCP)** servers and domain-specific skills to an agent (such as Claude Code, Cursor, or Cline) gives it direct access to compilers, simulators, and wave parsers instead of stuffing raw RTL into a context window:

### Elaborated Hierarchy & Compiler Grounding
- **[`keplertech/naja-scope`](https://github.com/keplertech/naja-scope) (Open-Source MCP):** Loads elaborated SystemVerilog, Verilog, VHDL, or gate-level netlists so an agent can traverse module instances, trace combinational logic cones, and jump to exact `file:line` definitions. On structural queries against the RISC-V CVA6 core, `naja-scope` improved accuracy from 10/17 to 17/17 while cutting token usage by roughly 5x compared to text search.
- **AMIQ DVT MCP Server (Enterprise):** Hooks agents directly into DVT's live incremental compiler database across SystemVerilog, UVM, VHDL, `e`, and Portable Stimulus (PSS). Everything executes locally inside your corporate network with zero outbound IP exposure.

### Cycle-Accurate Waveform Debugging
- **[`jiegec/waveform-mcp`](https://github.com/jiegec/waveform-mcp):** A fast Rust MCP server built on the `wellen` waveform library for inspecting **VCD and FST** traces. Agents can evaluate conditional events across millions of cycles using bit slices, `$past(signal)`, and protocol handshakes like `TOP.axi_awvalid && TOP.axi_awready` to pinpoint the exact cycle a transaction went sideways.
- **[`SeanMcLoughlin/mcp-vcd`](https://github.com/SeanMcLoughlin/mcp-vcd):** A lightweight Python MCP server for querying `.vcd` signal transitions over specific timestamp ranges.

### Verification Skills, Testbenches & Formal Loops
- **[`codejunkie99/Gateflow-Plugin`](https://github.com/codejunkie99/Gateflow-Plugin):** Orchestrates a `Create -> Lint -> Fix -> Simulate -> Formally Verify` workflow across SystemVerilog, Verilog, and VHDL. Two sub-skills are directly built for DV:
  - `/gf-formal`: Converts plain-English safety requirements (e.g., *"prove the FIFO never overflows or underflows simultaneously"*) into SVA `assert property` blocks, builds SymbiYosys (`.sby`) configurations, runs bounded model checking, and translates counterexample traces into root-cause explanations.
  - `/gf-cocotb`: Scaffolds Python `cocotb` coroutines, drivers, monitors, `cocotbext` bus interfaces (AXI, SPI, UART), and simulator Makefiles for Verilator and Icarus Verilog.
- **[`tusharpathaknyu/UVMForge`](https://github.com/tusharpathaknyu/UVMForge):** Generates IEEE 1800.2 / UVM 1.2 agent/env scaffolding from **IP-XACT** or **SystemRDL** register descriptions, synthesizes standard bus protocol assertions (APB, AXI4-Lite, I2C, SPI, UART), and reads UCDB/UCIS coverage reports to write sequences targeting 0%-hit bins—with built-in support for local Ollama models.
- **[`ssql2014/mcp4eda`](https://github.com/ssql2014/mcp4eda):** Wraps open-source EDA tools (Verilator, Verible, GTKWave, formal/sim flows) as callable agent MCP tools to compile RTL, capture waveforms, check X/Z propagation, and inspect coverage reports.

---

## 2. Reference Architectures & Open-Source Showcases

See [docs/practitioners.md](./practitioners.md) for the complete list, including:
- **[`NVlabs/VerilogCoder`](https://github.com/NVlabs/VerilogCoder) & [`NVlabs/verilog-eval`](https://github.com/NVlabs/verilog-eval) (NVIDIA Research):** Combines a Task and Circuit Relation Graph planner with an AST-based waveform tracing tool that walks backward from failing output signals through combinational and sequential logic cones to isolate functional mismatches—hitting 94.2% pass rates on VerilogEval-Human v2.
- **[`AnandMenon12/OpenTitan_RAG_SVAGEN`](https://github.com/AnandMenon12/OpenTitan_RAG_SVAGEN):** Demonstrates Retrieval-Augmented Generation (RAG) over real **OpenTitan** IP hardware specifications to synthesize context-grounded SVA properties.
- **[`shailja-thakur/AutoChip`](https://github.com/shailja-thakur/AutoChip):** Clean baseline demonstrating closed-loop compiler error and simulation mismatch feedback loops against hardware testbenches.
- **[`Thinklab-SJTU/Awesome-LLM4EDA`](https://github.com/Thinklab-SJTU/Awesome-LLM4EDA) & [`panhaiqi/awesome-llm-for-rtl-generation`](https://github.com/panhaiqi/awesome-llm-for-rtl-generation):** Actively maintained indexes tracking verification benchmarks (RTLLM 2.0, RTL-Repo, AssertEval), self-checking testbench frameworks (AutoBench, CorrectBench), and formal verification papers.

---

## 3. High-ROI DV Workflows vs. Sign-Off Traps

Verification is fundamentally an exercise in **measurable confidence**. Generating code fast is useless if it introduces silent false positives into your sign-off matrix.

### Where AI Saves Hours Immediately
- **Overnight Regression Triage:** Have an agent parse failing log files, UVM fatal/error summaries, and assertion IDs to group 400 overnight failures into ~5 distinct root-cause buckets—so you open one representative seed per bucket instead of sifting through log noise all morning. *(Implemented in this repo via `scripts/triage_logs.py` and `/regression-triage`.)*
- **Python `cocotb` Benches & Golden Models:** Frontier models are vastly stronger at Python than intricate UVM macro hierarchies. Because `cocotb` co-simulates natively with VCS, Questa, Xcelium, Riviera-PRO, and Verilator, using agents to write Python transaction generators, DSP/math golden reference models, and protocol monitors delivers rapid, clean results. *(Implemented via `/cocotb-bench` and `sandbox/fifo_sync/`.)*
- **SystemRDL / Spec-to-SVA Drafting:** Extracting bitfields, reset values, access policies, and state transitions from structured specs or register tables into draft SVA properties and register test sequences. *(Implemented via `/spec-to-sva` and `sandbox/fifo_sync/spec/fifo_regs.rdl`.)*

### Critical Sign-Off Guardrails
- **Never trust "it compiles" on AI-generated SVA:** Roughly half of LLM-generated assertions that pass compilation are functionally wrong or **vacuously true** (e.g., an antecedent that can never trigger). Prompt the agent to generate **five candidate properties** per invariant, include `cover property` witnesses, and let a formal solver filter out broken candidates; multi-candidate formal filtering boosts FSM assertion accuracy from ~37% to ~90%.
- **Watch out for the 100% coverage illusion:** Both commercial ML engines (Synopsys VSO.ai, Cadence Verisium) and custom coverage agents excel at steering constraints toward empty bins you wrote, **but they will never flag a corner case you forgot to include in your covergroup**. Verification planning and functional coverage architecture become *more* critical with AI, not less.
- **Expect steep drop-offs at SoC boundaries:** Agents handle self-contained IP blocks (FIFOs, DMA channels, AXI4-Lite peripherals) well, but struggle on cross-clock-domain (CDC) metastability, cache-coherent interconnect races, system-level power state transitions, and mixed-signal boundaries.

---

## 4. 5-Step Sandbox-to-Workstation Ramp-Up

1. **Set up an IP-safe open-source sandbox on a personal machine:** Never paste employer RTL, register maps, or microarchitecture specs into public cloud models. Start with the included [`sandbox/fifo_sync/`](../sandbox/fifo_sync/) playground (or pull an OpenTitan IP block like `prim_fifo_sync` or `uart`) running Verilator (5.0+), SymbiYosys, and `cocotb` locally or inside `.devcontainer/`.
2. **Attach elaborated hierarchy and waveform MCPs:** Stop the agent from guessing signal paths via text search or hallucinating timing relationships:
   ```bash
   # Elaborated RTL hierarchy and fan-in/fan-out cone navigation
   claude mcp add --scope project naja-scope -- uvx naja-scope

   # Cycle-accurate VCD/FST waveform query server
   cargo install --git https://github.com/jiegec/waveform-mcp
   claude mcp add --scope project waveform-mcp -- waveform-mcp
   ```
3. **Run a closed-loop `cocotb` and formal SVA pass:** Use `/cocotb-bench` and `/formal-prove` (or `codejunkie99/Gateflow-Plugin`'s `/gf-cocotb` and `/gf-formal`) to exercise `sandbox/fifo_sync`, verifying both clean proofs and witness traces so no assertion passes vacuously.
4. **Lock down Referee files mechanically:** This repo wires `.claude/hooks/protect_referee.py` (`PreToolUse`), `.claude/hooks/check_sva_hygiene.py` (`PostToolUse`), `AGENTS.md`, and `.cursor/rules/` so `referee/`, `scoreboard/`, `assertions/`, `coverage/`, and `spec/` are **strictly read-only** whenever the agent iterates on stimulus or debugs RTL mismatches.
5. **Bring validated workflows onto approved corporate infrastructure:** Once you know which prompts, hooks, and tool loops actually cut debug time, deploy those exact patterns onto your company's internal VPC or on-prem LLM gateway—starting with **overnight failure clustering**, **SystemRDL-to-SVA drafting**, and local compiler bridges like **AMIQ DVT MCP Server**.
