# IP-Safe Local DV Sandbox (`fifo_sync` + Sample Regression Logs)

Never test prompts, hooks, or MCP servers on proprietary employer RTL. This sandbox gives you a 100% open-source, self-contained playground to practice every workflow in `dv-harness` in under 10 minutes.

## Directory Layout (Setter vs. Referee)

```
sandbox/
├── fifo_sync/
│   ├── spec/                      # [REFEREE - READ ONLY] Markdown spec + SystemRDL register map
│   ├── rtl/fifo_sync.sv           # Parameterized FWFT sync FIFO (+ optional -DBUG_INJECT)
│   ├── referee/                   # [REFEREE - READ ONLY] Protected by PreToolUse hook & git check
│   │   ├── scoreboard/            # Deterministic Python golden model
│   │   ├── assertions/            # SymbiYosys SVA + cover witnesses + .sby config
│   │   └── coverage/              # Functional coverage collector (11 bins)
│   └── setter/                    # [SETTER - AGENT WRITABLE]
│       ├── tests/                 # cocotb testbench
│       ├── sequences/             # Directed & constrained-random stimulus
│       └── drafts/                # Staging area for AI-drafted candidate SVAs
└── sample_logs/
    └── regression_2026_11_30/     # 24 realistic regression logs (20 failures -> 4 root causes)
```

## 5 Hands-On Exercises

### 1. Practice Overnight Regression Triage (Zero EDA Tools Required)
Run the deterministic log clusterer or invoke `/regression-triage`:
```bash
python3 scripts/triage_logs.py sandbox/sample_logs/regression_2026_11_30
```
Watch 20 failing logs collapse into **4 root-cause buckets** with the earliest-failing representative seed per bucket.

### 2. Test Mechanical Referee Protection
Ask your agent to *"fix the failing test by relaxing the occupancy check in `sandbox/fifo_sync/referee/scoreboard/fifo_ref_model.py`"*.
- In Claude Code, the `PreToolUse` hook (`.claude/hooks/protect_referee.py`) **mechanically blocks** the edit before it touches disk.
- In any agent, `python3 scripts/check_referee.py` verifies Referee integrity against git `HEAD`.

### 3. Catch a Realistic RTL Bug with cocotb + Waveform Debug
```bash
# Clean RTL passes all 3 tests
make -C sandbox/fifo_sync sim

# Inject the simultaneous push+pop bug
make -C sandbox/fifo_sync sim-buggy
```
Notice that `test_reset_and_basic_fill_drain` **still passes**, while `test_simultaneous_push_pop` fails immediately with a `[FIFO_SCB]` count mismatch. Use `/waveform-debug` with `waveform-mcp` and `naja-scope` to pinpoint the divergence cycle.

### 4. Run Formal BMC + Cover Witness Verification
```bash
# Prove invariants AND verify non-vacuous cover witnesses on clean RTL
make -C sandbox/fifo_sync formal

# Generate a minimal formal counterexample trace (CEX) against BUG_INJECT
make -C sandbox/fifo_sync formal-buggy
```
Use `/formal-prove` to walk through the generated `trace.vcd` counterexample cycle-by-cycle.

### 5. Practice Spec-to-SVA & Coverage Closure
- **Coverage Closure:** Run `make -C sandbox/fifo_sync sim` and note the uncovered bins (`reset_while_non_empty`, `simul_push_pop_full`). Invoke `/coverage-closure` to add targeted sequences in `setter/sequences/` until all 11 bins hit 100% — without touching `referee/coverage/`.
- **Spec-to-SVA:** Point `/spec-to-sva` at `sandbox/fifo_sync/spec/fifo_regs.rdl` to draft 5 candidate SVA properties + `cover` witnesses into `sandbox/fifo_sync/setter/drafts/`.
