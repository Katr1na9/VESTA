import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E3B_JOINABILITY_CENSUS_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e3b-joinability-contract-v0.1.json"


def load(path): return json.loads(path.read_text(encoding="utf-8"))


class VestaE3BJoinabilityTests(unittest.TestCase):
    def test_rules_frozen_and_no_comparison(self):
        contract = load(GOV)
        self.assertFalse(contract["results_observed_before_freeze"])
        self.assertFalse(contract["comparative_runs_authorized"])
        self.assertEqual("PINNED_ORTHRUS_PUBLIC_POI", contract["route_a"]["seed_source"])

    def test_joinable_registry_is_deterministic(self):
        registry = load(OUT / "joinable_unit_registry.json")
        self.assertGreaterEqual(registry["joinable_units"], 1)
        self.assertEqual(registry["joinable_units"], len(registry["units"]))
        self.assertEqual(len(registry["units"]), len({row["unit_id"] for row in registry["units"]}))
        self.assertTrue(all(row["A1_contract_compatible"] and row["A2_contract_compatible"] and row["A4_contract_compatible"] for row in registry["units"]))

    def test_route_b_and_granularity_gaps_reported(self):
        census = load(OUT / "joinability_census.json")
        self.assertIn("route_b_natural_b9_intersection", census)
        gaps = load(OUT / "granularity_alignment_gap_register.json")
        self.assertTrue(gaps["POI_vs_seed_terminal_gap_registered"])
        self.assertTrue(gaps["Q_value_gap_registered"])
        self.assertFalse(census["comparative_runs_executed"])

    def test_lint_replay_and_e2_unchanged(self):
        proc = subprocess.run([sys.executable, str(REPO / "09-experiments/scripts/vesta_e3b_lint.py"), "--check"], cwd=REPO, text=True, capture_output=True)
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        self.assertEqual("MATCH", load(OUT / "replay_report.json")["status"])
        self.assertEqual("MATCH", load(OUT / "pin_validation.json")["overall"])


if __name__ == "__main__": unittest.main()
