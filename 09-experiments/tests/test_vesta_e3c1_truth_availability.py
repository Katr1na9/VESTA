import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E3C1_ALT_TRUTH_AVAILABILITY_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e3c1-alt-truth-availability-v0.1.json"


def load(path): return json.loads(path.read_text(encoding="utf-8"))


class VestaE3C1TruthAvailabilityTests(unittest.TestCase):
    def test_all_schemes_and_cells_audited(self):
        audit = load(OUT / "scheme_availability_audit.json")
        self.assertEqual({"SCHEME_1", "SCHEME_2", "SCHEME_3"}, {row["scheme_id"] for row in audit["schemes"]})
        matrix = load(OUT / "unit_alternative_availability_matrix.json")
        self.assertEqual(16, len(matrix["cells"]))
        self.assertTrue(all(row["availability"] in {"FEASIBLE", "PARTIAL", "UNAVAILABLE"} for row in matrix["cells"]))

    def test_recommendation_is_design_not_truth(self):
        governance = load(GOV)
        recommendation = load(OUT / "recommended_construction_path.json")
        self.assertEqual("SCHEME_1", recommendation["recommended_scheme"])
        self.assertFalse(recommendation["full_truth_constructed"])
        self.assertFalse(governance["E3C2_AUTHORIZED"])
        self.assertFalse(governance["false_exclusion_findings_authorized"])

    def test_circularity_passes(self):
        circularity = load(OUT / "circularity_checklist.json")
        self.assertEqual("PASS", circularity["status"])
        self.assertTrue(circularity["independent_implementation_required"])
        self.assertTrue(circularity["independent_raw_archive_authority_available"])
        self.assertFalse(circularity["vesta_outputs_used_as_truth"])
        self.assertFalse(circularity["b9_outputs_used_as_truth"])

    def test_lint_replay_and_e2_unchanged(self):
        proc = subprocess.run([sys.executable, str(REPO / "09-experiments/scripts/vesta_e3c1_lint.py"), "--check"], cwd=REPO, text=True, capture_output=True)
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        self.assertEqual("MATCH", load(OUT / "replay_report.json")["status"])
        self.assertEqual("MATCH", load(OUT / "pin_validation.json")["overall"])


if __name__ == "__main__": unittest.main()
