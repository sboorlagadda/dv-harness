# Sample Overnight Regression Logs

This directory contains 24 synthetic, IP-safe simulation logs (`regression_2026_11_30/`) modeled after real ASIC UVM/SVA overnight regressions:

- **4 passing logs** (`UVM_ERROR : 0`, `UVM_FATAL : 0`)
- **20 failing logs** that collapse into **4 distinct root-cause buckets**:
  1. `UVM_ERROR [FIFO_SCB]` — Simultaneous push+pop occupancy drift (`count` mismatch)
  2. `SVA_FAIL` — `a_count_matches_ref` assertion failure on wrap-around
  3. `UVM_FATAL [AXI_MON]` — Unknown `X` value detected on `axi_awvalid` after reset release
  4. `UVM_FATAL [PH_TIMEOUT]` — Drain-phase watchdog timeout due to stalled credit return

Try triaging them deterministically or with the `/regression-triage` skill:

```bash
python3 scripts/triage_logs.py sandbox/sample_logs/regression_2026_11_30
```
