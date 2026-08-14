import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_r12_closed_scope_certified_stop_execution.py"
VERIFIER = ROOT / "09-experiments/scripts/vesta_r12_independent_verifier.py"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class R12CertifiedStopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r12 = load_module(SCRIPT, "vesta_r12")

    def hard(self):
        return {
            "base_SAT": True,
            "support_SAT": True,
            "all_registered_alternatives_UNSAT": True,
            "candidate_domain_exhaustive_or_solver_complete": True,
            "bc_obligation_discharged": True,
            "exactly_one_certified_candidate": True,
            "no_UNKNOWN_no_timeout_no_scope_violation": True,
            "independent_verifier_ACCEPT": True,
        }

    def test_failure_priority_is_frozen(self):
        predicates = self.hard()
        predicates["all_registered_alternatives_UNSAT"] = False
        predicates["bc_obligation_discharged"] = False
        predicates["independent_verifier_ACCEPT"] = False
        self.assertEqual("ALTERNATIVE_REMAINS_SAT", self.r12.primary_failure_code(predicates, {}))

    def test_query_stop_requires_every_hard_predicate(self):
        issued = self.r12.adjudicate_card("QUERY_LEVEL_READY", self.hard(), {})
        self.assertEqual("QUERY_LEVEL_CERTIFIED_STOP", issued["STOP_LABEL"])
        bad = self.hard()
        bad["all_registered_alternatives_UNSAT"] = False
        refused = self.r12.adjudicate_card("QUERY_LEVEL_READY", bad, {})
        self.assertEqual("STOP_NOT_ISSUED", refused["STOP_LABEL"])
        self.assertEqual("ALTERNATIVE_REMAINS_SAT", refused["failure_code"])

    def test_component_stop_label_is_scope_limited(self):
        issued = self.r12.adjudicate_card("COMPONENT_LEVEL_READY", self.hard(), {})
        self.assertEqual("COMPONENT_LEVEL_CERTIFIED_STOP", issued["STOP_LABEL"])
        self.assertFalse(issued["full_trace_stop_claimed"])

    def test_multiple_sat_component_candidates_block_stop(self):
        nodes = [
            {"node_id": "N1", "critical": True, "required_claim_ids": ["C1"]},
            {"node_id": "N2", "critical": True, "required_claim_ids": ["C2"]},
        ]
        report = self.r12.solve_component_domain(nodes, {"C1", "C2"})
        self.assertEqual(["N1", "N2"], report["SAT_candidates"])
        self.assertFalse(report["all_registered_alternatives_UNSAT"])
        self.assertFalse(report["exactly_one_certified_candidate"])

    def test_empty_component_obligation_is_unknown_not_sat(self):
        report = self.r12.solve_component_domain(
            [{"node_id": "N1", "critical": True, "required_claim_ids": []}], set()
        )
        self.assertEqual(["N1", "NO_REGISTERED_MEDIATOR"], report["UNKNOWN_candidates"])
        self.assertFalse(report["no_UNKNOWN_no_timeout_no_scope_violation"])

    def test_query_domain_with_sat_alternative_blocks_stop(self):
        report = self.r12.solve_query_statuses(True, True, False)
        self.assertEqual(["ANCHOR_DIRECT_EVENT_REQUIRED", "ALT_OTHER_DIRECT_EVENT"], report["SAT_candidates"])
        self.assertFalse(report["all_registered_alternatives_UNSAT"])

    def test_route_gate(self):
        self.assertEqual("PASS_CERTIFIED_STOP_ISSUED", self.r12.route_r12(1, 0, 15, True))
        self.assertEqual("PARTIAL_STOP_WITH_HOLES", self.r12.route_r12(1, 1, 14, True))
        self.assertEqual("FAIL_NO_CERTIFIED_STOP", self.r12.route_r12(0, 0, 16, True))
        self.assertEqual("FAIL_PROTOCOL_INCOMPLETE", self.r12.route_r12(0, 0, 15, False))

    def test_query_cards_never_inflate_independent_attacks(self):
        report = self.r12.independence_fence([{"readiness": "QUERY_LEVEL_READY", "query_is_independent_attack": False, "independent_block_id": "B9"}] * 8)
        self.assertEqual(0, report["N_INDEPENDENT_ATTACKS_CLAIMED"])
        self.assertEqual(1, report["N_QUERY_LINEAGE_BLOCKS"])

    def test_no_prohibited_parallel_lines(self):
        self.assertFalse(self.r12.U_LINE_STARTED)
        self.assertFalse(self.r12.R21_STARTED)
        self.assertFalse(self.r12.SUPERIORITY_AUTHORIZED)

    def test_independent_verifier_does_not_import_executor(self):
        source = VERIFIER.read_text(encoding="utf-8")
        self.assertNotIn("import vesta_r12_closed_scope_certified_stop_execution", source)
        self.assertNotIn("from vesta_r12_closed_scope_certified_stop_execution", source)


if __name__ == "__main__":
    unittest.main()
