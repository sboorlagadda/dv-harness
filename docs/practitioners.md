# Hardware Practitioners, Field Reports & Reference Repositories

Curated, hype-free resources for ASIC Design Verification engineers building agentic verification workflows.

## Practitioners & Field Reports to Follow

- **The Art of Verification:** Read *"AI in ASIC Verification: A Practical Method (With Limits)"*, *"The Practical Verification Debug Guide (+ AI-Assisted Debug)"*, and *"Portable Stimulus (PSS) Guide 2026"* for UVM-specific integration patterns and log hygiene practices.
- **Mike Bartley (*EE Times*):** Read *"AI in Design Verification: Where It Works and Where It Doesn't"* and *"AI in Design Verification: From Experimentation to Measurable Capability"* for candid analysis on verification confidence, methodology governance, and engineering metrics.
- **Harry Foster (*Siemens Verification Academy* / *Semiconductor Engineering*):** Read *"Human-Centered Agentic AI Workflows for RTL Verification"* alongside the *Wilson Research Group Functional Verification Study* for industry data on bounded agent autonomy and sign-off accountability.
- **Haoxing (Mark) Ren (*NVIDIA Developer Blog*):** Covers *ChipNeMo*, *VerilogCoder*, *Marco*, and graph-based circuit retrieval from NVIDIA's Design Automation Research group.
- **Brian Bailey (*Semiconductor Engineering*) & William Wang (*ChipAgents*):** Check Bailey's *"Toward Agentic Verification"* and Wang's breakdowns of enterprise DV workflows (automated failure ticket root-causing, keeping UVM agents synced across RTL port churn, and *Build-A-Chip-Bench*).
- **ControlPaths Blog:** Practical hardware-in-the-loop tutorials showing how to connect custom MCP servers directly to lab instruments (Red Pitaya) and FPGA boards for automated bench verification.

## Open-Source Tooling & MCP Servers

| Repository | Focus |
| :--- | :--- |
| [`keplertech/naja-scope`](https://github.com/keplertech/naja-scope) | Elaborated SV/Verilog/VHDL/netlist hierarchy & logic-cone MCP server |
| [`jiegec/waveform-mcp`](https://github.com/jiegec/waveform-mcp) | Fast Rust (`wellen`) MCP server for VCD & FST cycle-accurate queries |
| [`SeanMcLoughlin/mcp-vcd`](https://github.com/SeanMcLoughlin/mcp-vcd) | Lightweight Python MCP server for `.vcd` signal transition queries |
| [`codejunkie99/Gateflow-Plugin`](https://github.com/codejunkie99/Gateflow-Plugin) | Closed-loop Claude Code hardware plugin (`/gf-formal`, `/gf-cocotb`) |
| [`tusharpathaknyu/UVMForge`](https://github.com/tusharpathaknyu/UVMForge) | IP-XACT / SystemRDL -> UVM 1.2 agents, assertions & coverage closure (Ollama supported) |
| [`rpjayaraman/RTL2UVM`](https://github.com/rpjayaraman/RTL2UVM) | `pyslang`-based RTL-to-UVM testbench skeleton generator |
| [`ssql2014/mcp4eda`](https://github.com/ssql2014/mcp4eda) | EDA MCP collection (Verilator, Verible, GTKWave, sim/formal tools) |

## Research Architectures & Benchmarks

| Repository | Focus |
| :--- | :--- |
| [`NVlabs/VerilogCoder`](https://github.com/NVlabs/VerilogCoder) & [`NVlabs/verilog-eval`](https://github.com/NVlabs/verilog-eval) | Task & Circuit Relation Graph planner + AST waveform tracer (NVIDIA Research) |
| [`AnandMenon12/OpenTitan_RAG_SVAGEN`](https://github.com/AnandMenon12/OpenTitan_RAG_SVAGEN) | RAG over OpenTitan IP specs for context-grounded SVA synthesis |
| [`shailja-thakur/AutoChip`](https://github.com/shailja-thakur/AutoChip) | Closed-loop compiler + simulation mismatch feedback loop baseline |
| [`Thinklab-SJTU/Awesome-LLM4EDA`](https://github.com/Thinklab-SJTU/Awesome-LLM4EDA) | Curated LLM4EDA papers, benchmarks (RTLLM 2.0, AssertEval), and formal work |
| [`panhaiqi/awesome-llm-for-rtl-generation`](https://github.com/panhaiqi/awesome-llm-for-rtl-generation) | Index of RTL generation, AutoBench, CorrectBench, and verification benchmarks |
