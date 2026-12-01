#!/usr/bin/env python3
"""Deterministic regression failure clustering for ASIC DV logs.

Parses UVM_FATAL / UVM_ERROR, SystemVerilog Assertion failures, Verilator errors,
and cocotb/pytest failures across a directory of simulation logs, normalizes
instance-specific numbers (timestamps, hex payloads, cycle counts), and clusters
failures into distinct root-cause buckets with one representative seed per bucket.

Usage:
    python3 scripts/triage_logs.py sandbox/sample_logs/regression_2026_11_30
    python3 scripts/triage_logs.py sandbox/sample_logs/regression_2026_11_30 --json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

# Ordered by priority: capture the primary root cause rather than downstream noise.
# Supports UVM, SVA, Synopsys VCS, Cadence Xcelium, Siemens Questa, Verilator, cocotb,
# and Formal (JasperGold / VC Formal / SymbiYosys) log formats.
ERROR_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("UVM_FATAL", re.compile(r"\bUVM_FATAL\b(?:\s+([^\s(]+(?:\(\d+\))?))?\s*@\s*([^:]+):\s*(?:\[([^\]]+)\])?\s*(.*)")),
    ("UVM_ERROR", re.compile(r"\bUVM_ERROR\b(?:\s+([^\s(]+(?:\(\d+\))?))?\s*@\s*([^:]+):\s*(?:\[([^\]]+)\])?\s*(.*)")),
    ("VCS_ERROR", re.compile(r"\b(?:Error|Fatal)-\[([^\]]+)\]\s*(.*)")),
    ("XCELIUM_ERROR", re.compile(r"\b(?:xmsim|xmelab|xmvlog|xrun):\s*\*[EF],([A-Za-z0-9_]+)\s*(.*)")),
    ("QUESTA_ERROR", re.compile(r"\*\*\s*(?:Error|Fatal)(?:\s*\([^)]+\))?:\s*(?:\(([^)]+)\)\s*)?(.*)")),
    ("FORMAL_CEX", re.compile(r"\b(?:Property|Assert)\s+([^\s:]+)\s+(?:falsified|failed)\b[:\s]*(.*)", re.IGNORECASE)),
    ("SVA_FAIL", re.compile(r"(?:Assertion|SVA)\s+(?:failed|error)\b[:\s]*(.*)", re.IGNORECASE)),
    ("VERILATOR_ASSERT", re.compile(r"%Error:\s*[^:]+:\d+:\s*Assertion failed in\s*([^:]+):?\s*(.*)")),
    ("COCOTB_FAIL", re.compile(r"(?:AssertionError|SimTimeoutError|FAILED)\b[:\s]*(.*)")),
    ("TIMEOUT", re.compile(r"\b(?:WATCHDOG|SIMULATION TIMEOUT|PH_TIMEOUT|TEST_TIMEOUT)\b[:\s]*(.*)", re.IGNORECASE)),
]

SEED_PATTERN = re.compile(r"(?:seed|RANDOM_SEED|ntb_random_seed|svseed)\s*[=:]\s*(\d+)", re.IGNORECASE)
TEST_PATTERN = re.compile(r"(?:UVM_TESTNAME|test_name|TEST)\s*[=:]\s*([A-Za-z0-9_.\-]+)")
TIME_PATTERN = re.compile(r"(?:@|\btime\s*:?)\s*(\d+(?:\.\d+)?\s*(?:fs|ps|ns|us|ms|s)?)", re.IGNORECASE)
PASS_MARKER = re.compile(r"(?:\bTEST\s+PASSED\b|\bUVM_ERROR\s*:\s*0\b.*?\bUVM_FATAL\s*:\s*0\b|PASS=1\s+FAIL=0)", re.DOTALL)


@dataclass
class FailureRecord:
    log_file: str
    test_name: str
    seed: str
    category: str
    tag: str
    timestamp: str
    raw_line: str
    normalized_signature: str


@dataclass
class FailureBucket:
    bucket_id: str
    category: str
    tag: str
    signature: str
    count: int
    representative_log: str
    representative_seed: str
    representative_test: str
    representative_timestamp: str
    sample_line: str
    logs: list[str] = field(default_factory=list)


def normalize_message(msg: str) -> str:
    """Strip variable hex payloads, timestamps, cycle counts, and seed numbers."""
    text = msg.strip()
    text = re.sub(r"0x[0-9a-fA-F_]+", "<HEX>", text)
    text = re.sub(r"\b\d+'[hHbBdD][0-9a-fA-FxXzZ_]+\b", "<SV_LIT>", text)
    text = re.sub(r"@\s*\d+(?:\.\d+)?\s*(?:fs|ps|ns|us|ms|s)?", "@<TIME>", text, flags=re.IGNORECASE)
    text = re.sub(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*([=:])\s*-?\d+\b", r"\1\2<N>", text)
    text = re.sub(r"\b\d+(?:\.\d+)?\s*(?:fs|ps|ns|us|ms)\b", "<TIME>", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d{2,}\b", "<N>", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_timestamp_sort_key(ts: str) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)", ts or "")
    return float(m.group(1)) if m else float("inf")


def parse_log_file(path: Path) -> FailureRecord | None:
    """Parse a single simulation log and return its primary FailureRecord, or None if passing."""
    content = path.read_text(encoding="utf-8", errors="replace")

    seed_match = SEED_PATTERN.search(content) or re.search(r"seed[_-]?(\d+)", path.name, re.IGNORECASE)
    seed = seed_match.group(1) if seed_match else "unknown"

    test_match = TEST_PATTERN.search(content)
    test_name = test_match.group(1) if test_match else path.stem

    # Scan line by line to capture the earliest primary failure in chronological order.
    first_match: tuple[str, str, str, str, str] | None = None
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        # Ignore UVM summary counters like "UVM_ERROR :    0"
        if re.match(r"^UVM_(?:ERROR|FATAL)\s*:\s*\d+\s*$", stripped):
            continue

        for category, pattern in ERROR_PATTERNS:
            m = pattern.search(stripped)
            if not m:
                continue

            if category in ("UVM_FATAL", "UVM_ERROR"):
                timestamp = (m.group(2) or "").strip()
                tag = (m.group(3) or category).strip()
                detail = (m.group(4) or stripped).strip()
                # Also extract bracketed [TAG] from detail if the hierarchy had no tag
                if tag == category:
                    bracket = re.search(r"\[([A-Za-z0-9_.\-]+)\]\s*(.*)", detail)
                    if bracket:
                        tag = bracket.group(1)
                        detail = bracket.group(2)
            elif category in ("VCS_ERROR", "XCELIUM_ERROR", "QUESTA_ERROR", "FORMAL_CEX", "VERILATOR_ASSERT"):
                ts_m = TIME_PATTERN.search(stripped)
                timestamp = ts_m.group(1).strip() if ts_m else ""
                tag = (m.group(1) or category).strip()
                detail = (m.group(2) or stripped).strip()
            else:
                ts_m = TIME_PATTERN.search(stripped)
                timestamp = ts_m.group(1) if ts_m else ""
                tag = category
                detail = (m.group(1) or stripped).strip()

            first_match = (category, tag, timestamp, stripped, detail)
            break

        if first_match:
            break

    if not first_match:
        return None

    category, tag, timestamp, raw_line, detail = first_match
    norm_detail = normalize_message(detail)
    signature = f"{category} [{tag}] {norm_detail}"

    return FailureRecord(
        log_file=str(path),
        test_name=test_name,
        seed=seed,
        category=category,
        tag=tag,
        timestamp=timestamp or "n/a",
        raw_line=raw_line,
        normalized_signature=signature,
    )


def cluster_logs(log_dir: Path) -> dict:
    """Cluster all .log files in a directory into root-cause buckets."""
    log_files = sorted(log_dir.rglob("*.log"))
    total_logs = len(log_files)
    passing_logs = 0
    grouped: dict[str, list[FailureRecord]] = {}

    for log_path in log_files:
        record = parse_log_file(log_path)
        if record is None:
            passing_logs += 1
            continue
        grouped.setdefault(record.normalized_signature, []).append(record)

    buckets: list[FailureBucket] = []
    for sig, records in sorted(grouped.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        # Pick the earliest-failing log as representative for fastest debug repro.
        rep = min(records, key=lambda r: (extract_timestamp_sort_key(r.timestamp), r.log_file))
        short_hash = hashlib.sha1(sig.encode("utf-8")).hexdigest()[:6].upper()
        buckets.append(
            FailureBucket(
                bucket_id=f"BKT-{short_hash}",
                category=rep.category,
                tag=rep.tag,
                signature=sig,
                count=len(records),
                representative_log=rep.log_file,
                representative_seed=rep.seed,
                representative_test=rep.test_name,
                representative_timestamp=rep.timestamp,
                sample_line=rep.raw_line,
                logs=[r.log_file for r in records],
            )
        )

    failing_logs = total_logs - passing_logs
    return {
        "log_dir": str(log_dir),
        "total_logs": total_logs,
        "passing_logs": passing_logs,
        "failing_logs": failing_logs,
        "bucket_count": len(buckets),
        "buckets": [asdict(b) for b in buckets],
    }


def render_markdown(report: dict) -> str:
    lines: list[str] = [
        f"# Regression Triage Summary: `{report['log_dir']}`",
        "",
        f"- **Total logs scanned:** {report['total_logs']}",
        f"- **Passing:** {report['passing_logs']}",
        f"- **Failing:** {report['failing_logs']}",
        f"- **Distinct failure buckets:** {report['bucket_count']}",
        "",
    ]

    if not report["buckets"]:
        lines.append("No failures detected.")
        return "\n".join(lines)

    lines.extend(
        [
            "| Bucket | Count | Share | Category / Tag | Rep. Seed | First Fail @ | Normalized Signature |",
            "| :--- | ---: | ---: | :--- | :--- | :--- | :--- |",
        ]
    )
    failing = max(report["failing_logs"], 1)
    for b in report["buckets"]:
        pct = 100.0 * b["count"] / failing
        sig_short = b["signature"][:90] + ("..." if len(b["signature"]) > 90 else "")
        lines.append(
            f"| `{b['bucket_id']}` | {b['count']} | {pct:.1f}% | `{b['category']}` / `{b['tag']}` "
            f"| `{b['representative_seed']}` | `{b['representative_timestamp']}` | `{sig_short}` |"
        )

    lines.append("")
    lines.append("## Representative Seeds to Open First")
    lines.append("")
    for b in report["buckets"]:
        lines.append(f"### {b['bucket_id']} ({b['count']} failures)")
        lines.append(f"- **Test:** `{b['representative_test']}` (seed `{b['representative_seed']}`)")
        lines.append(f"- **Representative log:** `{b['representative_log']}`")
        lines.append(f"- **First failure line:** `{b['sample_line']}`")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Cluster failing DV regression logs into root-cause buckets.")
    parser.add_argument("log_dir", type=Path, help="Directory containing simulation .log files")
    parser.add_argument("--json", action="store_true", help="Output structured JSON instead of Markdown")
    args = parser.parse_args()

    if not args.log_dir.exists():
        print(f"Error: directory not found: {args.log_dir}", file=sys.stderr)
        return 1

    report = cluster_logs(args.log_dir)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
