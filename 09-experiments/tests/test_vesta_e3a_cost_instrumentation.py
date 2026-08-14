import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E3A_COST_INSTRUMENTATION_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e3a-cost-instrumentation-v0.1.json"


def load(path): return json.loads(path.read_text(encoding="utf-8"))


class VestaE3ACostTests(unittest.TestCase):
    def test_protocol_frozen_before_timing(self):
        protocol = load(GOV)
        self.assertFalse(protocol["results_observed_before_freeze"])
        self.assertEqual(1, protocol["warmup_runs"])
        self.assertGreaterEqual(protocol["measured_repetitions"], 3)
        self.assertEqual(["A0", "A1", "A2", "A3", "A4", "M0", "M1", "M2", "M3"], protocol["public_arms"])

    def test_every_arm_has_required_metrics(self):
        required = {"wall_clock_seconds", "user_cpu_seconds", "system_cpu_seconds", "peak_rss_bytes", "bytes_scanned", "records_scanned", "output_bytes", "certificate_bytes", "issuer_time_seconds", "verifier_time_seconds"}
        for arm in ["A0", "A1", "A2", "A3", "A4", "M0", "M1", "M2", "M3"]:
            row = load(OUT / f"per_arm/{arm}.json")
            self.assertTrue(required <= set(row["summary"]))
            self.assertEqual({"query", "certification_overhead", "verification_overhead", "total_e2e"}, set(row["cost_partition"]))

    def test_semantics_and_e2_history_unchanged(self):
        replay = load(OUT / "semantic_replay.json")
        self.assertTrue(replay["SEMANTICS_UNCHANGED"])
        self.assertTrue(all(row["status"] == "MATCH" for row in replay["arms"]))
        pins = load(OUT / "pin_validation.json")
        self.assertEqual("MATCH", pins["overall"])
        self.assertFalse(load(OUT / "claim_ceiling.json")["E2_REWRITE"])

    def test_lint_and_replay(self):
        proc = subprocess.run([sys.executable, str(REPO / "09-experiments/scripts/vesta_e3a_lint.py"), "--check"], cwd=REPO, text=True, capture_output=True)
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        self.assertEqual("PASS", load(OUT / "lint_report.json")["status"])
        self.assertEqual("MATCH", load(OUT / "replay_report.json")["status"])


if __name__ == "__main__": unittest.main()
