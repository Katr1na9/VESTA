import ast
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_es_aware_stack_freeze.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_es_aware_stack_freeze_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-es-aware-stack-freeze-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_es_aware_stack_freeze", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class ESawareStackFreezeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_governance_frozen_before_manifest_and_47_pins_match(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertTrue(self.gov["entry_evidence_inspected_before_freeze"])
        self.assertFalse(self.gov["mechanism_outcomes_observed_before_freeze"])
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 47)

    def test_new_stack_identity_preserves_parent(self):
        manifest = self.m.build_stack_manifest(self.gov)
        self.assertEqual(manifest["stack_id"], "VESTA-ES-AWARE-STACK-v1")
        self.assertEqual(manifest["heritage"]["parent_stack_id"], "VESTA-POST-RI-STACK-v1")
        self.assertTrue(manifest["heritage"]["parent_bytes_unchanged"])

    def test_required_executables_and_charters_are_present(self):
        manifest = self.m.build_stack_manifest(self.gov)
        roles = {row["role"] for row in manifest["components"]}
        required = set(self.gov["stack_composition_schema"]["required_executable_roles"] +
                       self.gov["stack_composition_schema"]["required_charter_roles"])
        self.assertTrue(required <= roles)

    def test_protocols_and_semantics_are_pinned(self):
        protocols = self.gov["protocol_registry"]
        self.assertEqual(protocols["candidate_generation"]["protocol_id"], "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1")
        self.assertEqual(protocols["competition_sets"]["protocol_id"], "VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1")
        self.assertEqual(protocols["downstream_semantics"]["semantics_id"], "SDS2-SEMANTICS-1.0.0-UNCHANGED")

    def test_channel_ceiling_and_primary_endpoint(self):
        policy = self.gov["confirmatory_policy"]
        self.assertEqual(set(policy["EVALUABLE_CHANNELS"]), {"C1", "C2", "C4"})
        self.assertEqual(policy["C3_EFFECT"], "FORBIDDEN_NO_EFFECT")
        self.assertEqual(policy["PRIMARY_ENDPOINT"], "CARD_SHRINK")
        self.assertTrue(policy["NO_FIFTH_CHANNEL"])
        self.assertEqual(policy["channel_priority"], ["C2", "C1", "C4", "C3_NO_EFFECT"])

    def test_u4_and_fixture_are_isolated(self):
        isolation = self.gov["historical_denominator_isolation"]
        fixture = self.gov["fixture_noncredit"]
        self.assertFalse(isolation["es_aware_confirmatory_denominator_allowed"])
        self.assertTrue(isolation["U4_LEGACY_RETROFIT_FORBIDDEN"])
        self.assertEqual(isolation["n_u4_legacy_complete_units"], 0)
        self.assertEqual(fixture["result_class"], "MECHANISM_DIAGNOSTIC")
        self.assertFalse(fixture["confirmatory_claim"])

    def test_pre_u5_checklist_and_order_are_declarations_only(self):
        checklist = self.gov["pre_u5_freeze_checklist"]
        self.assertEqual(len(checklist["required_before_capture"]), 11)
        self.assertTrue(checklist["capture_before_task_definition_forbidden"])
        self.assertFalse(checklist["executed_in_this_work_order"])
        self.assertEqual(len(self.gov["post_capture_pipeline_order"]), 7)

    def test_all_mutation_paths_are_closed(self):
        self.assertFalse(any(self.gov["mutation_and_shopping_fences"].values()))
        self.assertFalse(any(self.gov["fences"].values()))

    def test_only_stack_freeze_authority_is_true(self):
        auth = self.gov["authorization"]
        self.assertTrue(auth["STACK_FREEZE_AUTHORIZED_BY_THIS_RESULT"])
        self.assertFalse(any(value for key, value in auth.items() if key != "STACK_FREEZE_AUTHORIZED_BY_THIS_RESULT"))

    def test_manifest_hash_is_deterministic_and_tamper_sensitive(self):
        manifest = self.m.build_stack_manifest(self.gov)
        self.assertEqual(self.m.stack_manifest_hash(manifest), self.m.stack_manifest_hash(self.m.build_stack_manifest(self.gov)))
        altered = copy.deepcopy(manifest)
        altered["confirmatory_policy"]["PRIMARY_ENDPOINT"] = "TAMPERED"
        self.assertNotEqual(self.m.stack_manifest_hash(manifest), self.m.stack_manifest_hash(altered))

    def test_issuer_emits_required_core_without_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.m.emit_once(Path(tmp), self.gov)
            self.assertTrue(result["sealed"])
            registry = json.loads((Path(tmp) / "es_aware_stack_registry.json").read_text(encoding="utf-8"))
            parallel = json.loads((Path(tmp) / "parallel_fence_report.json").read_text(encoding="utf-8"))
            self.assertEqual(registry["stack_id"], "VESTA-ES-AWARE-STACK-v1")
            self.assertFalse(parallel["U5_CAPTURE_PERFORMED"])
            self.assertFalse(parallel["SDS_ENGINE_RUN"])

    def test_manifest_hash_artifact_matches_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.m.emit_once(Path(tmp), self.gov)
            report = json.loads((Path(tmp) / "es_aware_stack_manifest_hash.json").read_text(encoding="utf-8"))
            self.assertEqual(report["sha256"], self.m.file_hash(Path(tmp) / "es_aware_stack_manifest.json"))

    def test_auditor_is_independent(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        forbidden = ("vesta_sds3_es_aware_stack_freeze", "vesta_sds3_es4_es_aware_candidate_generator",
                     "vesta_sds3_es2_explanation_unit_compiler", "vesta_sds2_support_discrimination_mechanism")
        self.assertFalse(any(fragment in name for fragment in forbidden for name in imports))


if __name__ == "__main__":
    unittest.main()
