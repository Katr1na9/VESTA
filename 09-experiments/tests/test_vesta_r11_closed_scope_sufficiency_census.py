import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_r11_closed_scope_sufficiency_census.py"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_r11", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VestaR11Tests(unittest.TestCase):
    def setUp(self):
        self.m = load_module()
        self.gov = json.loads((ROOT / self.m.GOV_REL).read_text(encoding="utf-8"))

    def test_census_only_and_holds(self):
        self.assertTrue(self.gov["census_only"])
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertFalse(self.gov["hard_holds"]["CERTIFIED_STOP_CLAIMED"])
        self.assertFalse(self.gov["hard_holds"]["SUPERIORITY_AUTHORIZED"])

    def test_query_selection_is_content_agnostic(self):
        rule = self.gov["query_family_selection"]
        self.assertFalse(rule["selection_uses_outcomes"])
        self.assertFalse(rule["selection_uses_ground_truth"])
        self.assertFalse(rule["selection_uses_content_rank"])

    def test_finite_q_deduplicates_and_sorts(self):
        unit = {"definition": {"target_q1": "Z", "alternative_family": ["B", "A", "B"]}}
        self.assertEqual(self.m.b9_query_values(unit), ["A", "B", "Z"])

    def test_b9_query_card_passes_all_five_structural_criteria(self):
        unit = {
            "unit_id": "U",
            "definition": {
                "target_q1": "Q1", "alternative_family": ["Q2"], "partition_id": "P",
                "corpus_sha256": "a" * 64, "direction": "FORWARD", "event_families": ["E"],
                "max_depth": 2, "time_start_nanos": 1, "time_end_nanos": 2,
            },
        }
        row = self.m.build_b9_card(unit)
        self.assertEqual([row[f"CS-{i}"] for i in range(1, 6)], ["PASS"] * 5)
        self.assertEqual(row["readiness"], "QUERY_LEVEL_READY")

    def test_component_domain_includes_explicit_none_value(self):
        config = {"cti_nodes": [{"node_id": "N2", "critical": True}, {"node_id": "N1", "critical": True}]}
        self.assertEqual(self.m.component_query_values(config), ["NO_REGISTERED_MEDIATOR", "N1", "N2"])

    def test_component_card_does_not_claim_bc_discharge(self):
        config = {"case_id": "C", "source_case_id": "R", "cti_nodes": [{"node_id": "N1", "critical": True}]}
        claims = [{"claim_id": "E1", "source_pointer": {"artifact_id": "A", "record_id": "R"}}]
        row = self.m.build_component_card(config, claims, "a" * 64, "b" * 64)
        self.assertFalse(row["bc_obligation_discharged"])
        self.assertEqual(row["readiness"], "COMPONENT_LEVEL_READY")

    def test_b10_identity_family_is_negative_scope_control(self):
        row = self.m.b10_negative_control()
        self.assertEqual(row["disposition"], "EXCLUDED_NOT_CONCLUSION_BEARING")
        self.assertFalse(row["counts_toward_closed_scope_candidates"])

    def test_gate_is_not_stop_or_significance(self):
        gate = self.m.r11_gate(8, True, True)
        self.assertEqual(gate["R11_GATE"], "PASS_READY_FOR_R12_STOP_EXECUTION")
        self.assertFalse(gate["certified_stop_claimed"])
        self.assertFalse(gate["threshold_is_population_significance"])
        self.assertFalse(gate["r12_authorized_by_this_result"])

    def test_query_units_are_not_independent_attacks(self):
        bundle = self.m.build_census_bundle(ROOT)
        self.assertTrue(bundle["independence"]["queries_are_not_independent_attacks"])
        self.assertEqual(bundle["independence"]["b9_independent_block_count"], 1)

    def test_bundle_is_deterministic_and_has_no_stop_result(self):
        a = self.m.build_census_bundle(ROOT)
        b = self.m.build_census_bundle(ROOT)
        self.assertEqual(self.m.canonical_bytes(a), self.m.canonical_bytes(b))
        self.assertFalse(a["certified_stop_claimed"])
        self.assertFalse(a["stop_execution_performed"])


if __name__ == "__main__":
    unittest.main()
