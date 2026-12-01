"""Unit tests for scripts/triage_logs.py against sandbox/sample_logs."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import triage_logs  # noqa: E402


class TestTriageLogs(unittest.TestCase):
    def test_clusters_sample_regression_into_four_buckets(self) -> None:
        log_dir = REPO_ROOT / "sandbox" / "sample_logs" / "regression_2026_11_30"
        report = triage_logs.cluster_logs(log_dir)

        self.assertEqual(report["total_logs"], 24)
        self.assertEqual(report["passing_logs"], 4)
        self.assertEqual(report["failing_logs"], 20)
        self.assertEqual(report["bucket_count"], 4)

        counts = [b["count"] for b in report["buckets"]]
        self.assertEqual(counts, [8, 5, 4, 3])

        # Largest bucket should pick earliest-failing seed (2013 @ 310ns)
        top_bucket = report["buckets"][0]
        self.assertEqual(top_bucket["tag"], "FIFO_SCB")
        self.assertEqual(top_bucket["representative_seed"], "2013")
        self.assertEqual(top_bucket["representative_timestamp"], "310ns")

        md = triage_logs.render_markdown(report)
        self.assertIn("Distinct failure buckets:** 4", md)
        self.assertIn("FIFO_SCB", md)


if __name__ == "__main__":
    unittest.main()
