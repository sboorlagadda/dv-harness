---
name: waveform-debug
description: Perform structured cycle-accurate waveform debugging and backward logic-cone tracing using waveform-mcp and naja-scope without converting gigabyte waves to text.
---

# Skill: Cycle-Accurate Waveform & Logic-Cone Debug

Use this skill when a simulation or formal run fails and produces a `.vcd` or `.fst` waveform dump.

## Guardrails

- **Never dump raw VCD/FST files into the context window** or run `cat` on waveform files.
- **Query waveforms symbolically** using `waveform-mcp` or `mcp-vcd` (cycle ranges, `$past(signal)`, handshake expressions like `valid && ready`).
- **Commercial waveform formats (`.fsdb`, `.shm`, `.wlf`):** `waveform-mcp` and `mcp-vcd` read open-source **VCD** and **FST** natively. On corporate Verdi / SimVision / Visualizer flows, either dump or extract only a **narrow failure window** (`[T_fail - 200 cycles, T_fail + 20 cycles]`) to VCD/FST (e.g., via `fsdb2vcd` + `vcd2fst` or windowed `$dumpvars`), or use your vendor's local debug bridge. Never convert a multi-gigabyte full-regression FSDB to VCD.
- **Trace structure using elaborated hierarchy** (`AMIQ DVT MCP` on corporate Linux farms, or `naja-scope` MCP locally) before guessing signal drivers with `grep`.

## Workflow

1. **Anchor on the exact failing cycle:**
   - Extract the failing timestamp/cycle, assertion name, or scoreboard mismatch from the simulator log.
   - Open the `.vcd`/`.fst` via `waveform-mcp` (`open_waveform`) and locate the mismatch cycle `T_fail`.

2. **Capture a narrow debug window (`[T_fail - 5, T_fail + 1]`):**
   - Query clock, reset, primary control handshakes (`push`, `pop`, `valid`, `ready`), state registers, pointers, and the mismatched output signal across that narrow window.

3. **Walk backward through the fan-in cone:**
   - Use `naja-scope` to trace the combinational and sequential drivers of the mismatched output signal.
   - Step back one clock cycle at a time until you find the **first cycle** where actual RTL state diverges from the Referee golden model or spec (`T_diverge`).

4. **Classify and Report:**
   - State `T_diverge` vs. `T_fail` (they are often several cycles apart!).
   - Show a compact cycle-by-cycle signal table around `T_diverge`.
   - Point to the exact `file:line` in RTL or stimulus responsible.
   - Classify as `RTL Bug`, `Stimulus Bug`, or `Spec Ambiguity` — never modify Referee files to paper over the mismatch.
