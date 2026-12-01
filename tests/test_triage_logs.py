"""Unit tests for scripts/triage_logs.py against sandbox/sample_logs."""

from __future__ import annotations

import sys
import tempfile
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

    def test_clusters_commercial_eda_log_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp)

            # Synopsys VCS (2 seeds -> 1 bucket)
            (log_dir / "vcs_seed101.log").write_text(
                "ntb_random_seed=101\nError-[SVA-FAIL] top.u_dut.a_no_ovf failed @ 540ns data=0xdead\n",
                encoding="utf-8",
            )
            (log_dir / "vcs_seed102.log").write_text(
                "ntb_random_seed=102\nError-[SVA-FAIL] top.u_dut.a_no_ovf failed @ 220ns data=0xbeef\n",
                encoding="utf-8",
            )

            # Cadence Xcelium (2 seeds -> 1 bucket)
            (log_dir / "xcelium_seed201.log").write_text(
                "svseed=201\nxmsim: *E,ASRTST (tb/sva.sv,42): (time 810 NS) Assertion a_req_gnt has failed\n",
                encoding="utf-8",
            )
            (log_dir / "xcelium_seed202.log").write_text(
                "svseed=202\nxmsim: *E,ASRTST (tb/sva.sv,42): (time 330 NS) Assertion a_req_gnt has failed\n",
                encoding="utf-8",
            )

            # Siemens Questa (1 seed -> 1 bucket)
            (log_dir / "questa_seed301.log").write_text(
                "svseed=301\n** Error: (vsim-3601) Iteration limit reached at Time: 900 ns\n",
                encoding="utf-8",
            )

            # JasperGold / VC Formal CEX (1 log -> 1 bucket)
            (log_dir / "jg_formal.log").write_text(
                "Property top.u_fifo.a_count_stable falsified at cycle=4\n",
                encoding="utf-8",
            )

            report = triage_logs.cluster_logs(log_dir)
            self.assertEqual(report["total_logs"], 6)
            self.assertEqual(report["failing_logs"], 6)
            self.assertEqual(report["bucket_count"], 4)

            categories = {b["category"]: b for b in report["buckets"]}
            self.assertEqual(categories["VCS_ERROR"]["count"], 2)
            self.assertEqual(categories["VCS_ERROR"]["representative_seed"], "102")
            self.assertEqual(categories["XCELIUM_ERROR"]["count"], 2)
            self.assertEqual(categories["XCELIUM_ERROR"]["representative_seed"], "202")
            self.assertEqual(categories["QUESTA_ERROR"]["tag"], "vsim-3601")
            self.assertEqual(categories["FORMAL_CEX"]["tag"], "top.u_fifo.a_count_stable")


if __name__ == "__main__":
    unittest.main()
