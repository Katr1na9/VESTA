import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_r22_observational_distinguishability_catalog_gap_audit.py"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_r22", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class VestaR22Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r22 = load_module()

    def test_priority_unresolvable_beats_all_other_labels(self):
        checks = {"P1": True, "P2": False, "P3": False, "P4": False, "P5": False, "P6": True}
        self.assertEqual(self.r22.classify_pair(checks), "UNRESOLVABLE_UNDER_FROZEN_CORPUS")

    def test_query_concurrent_witness_tie_is_equivalence_candidate(self):
        checks = {"P1": True, "P2": True, "P3": True, "P4": False, "P5": False, "P6": True}
        self.assertEqual(self.r22.classify_pair(checks), "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY")

    def test_component_union_collapse_is_catalog_gap(self):
        checks = {"P1": True, "P2": True, "P3": True, "P4": True, "P5": False, "P6": True}
        self.assertEqual(self.r22.classify_pair(checks), "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING")

    def test_card_rollup_uses_majority_then_priority(self):
        labels = ["DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING", "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY"]
        self.assertEqual(self.r22.primary_card_diagnosis(labels), "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY")

    def test_route_hints_are_non_authorizing(self):
        hints = self.r22.route_hints({"OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY": 8, "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING": 39, "DISTINGUISHING_ACTION_FEASIBLE_WITH_COST": 0, "UNRESOLVABLE_UNDER_FROZEN_CORPUS": 0})
        self.assertEqual(hints["HINT_R2A"], "PASS_READY_FOR_R2A_CATALOG_V2_CHARTER")
        self.assertFalse(hints["R2A_AUTHORIZED_BY_THIS_RESULT"])

    def test_actionable_drift_fails_layer_registry(self):
        with self.assertRaises(ValueError):
            self.r22.build_layer_registry(47, 47, 1)

    def test_governance_forbids_merge_and_r3(self):
        governance = json.loads((ROOT / "09-experiments/governance/gate2-vesta-r22-observational-distinguishability-catalog-gap-audit-v0.1.json").read_text(encoding="utf-8"))
        self.assertTrue(governance["diagnostic_rules"]["no_candidate_merge"])
        self.assertFalse(governance["claim_fences"]["R30_AUTHORIZED_BY_THIS_RESULT"])
        self.assertFalse(governance["claim_fences"]["R3_STARTED"])


if __name__ == "__main__":
    unittest.main()
