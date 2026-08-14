import ast
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_post_ri_stack_freeze.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_post_ri_stack_freeze_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-post-ri-stack-freeze-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_post_ri", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3PostRIStackFreezeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_governance_precedes_stack_hash_and_all_pins_match(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 27)

    def test_stack_id_and_required_roles_are_complete(self):
        manifest = self.m.build_stack_manifest(self.gov)
        self.assertEqual(manifest["stack_id"], "VESTA-POST-RI-STACK-v1")
        roles = {row["role"] for row in manifest["components"]}
        required = set(self.gov["stack_composition_schema"]["required_executable_roles"] +
                       self.gov["stack_composition_schema"]["required_charter_roles"])
        self.assertTrue(required <= roles)

    def test_protocol_registry_is_fully_versioned(self):
        protocols = self.gov["protocol_registry"]
        self.assertEqual(protocols["candidate_generation"]["version"], "1.0.0")
        self.assertEqual(protocols["natural_binding"]["schema_id"], "VESTA-B-CTRL-v1")
        self.assertEqual(protocols["rule_instance_enumeration"]["charter_id"], "VESTA-I-CTRL-v1")
        self.assertEqual(protocols["rule_instance_enumeration"]["version"], "1.0.0")

    def test_confirmatory_policy_keeps_channels_c3_ceiling_and_endpoint(self):
        policy = self.gov["confirmatory_policy"]
        self.assertEqual(set(policy["EVALUABLE_CHANNELS"]), {"C1", "C2", "C4"})
        self.assertEqual(policy["C3_EFFECT"], "FORBIDDEN_NO_EFFECT")
        self.assertEqual(policy["PRIMARY_ENDPOINT"], "CARD_SHRINK")
        self.assertTrue(policy["NO_FIFTH_CHANNEL"])
        self.assertEqual(policy["channel_priority"], ["C2", "C1", "C4", "C3_NO_EFFECT"])

    def test_historical_ctrl_and_ri2_instances_are_isolated(self):
        isolation = self.gov["historical_denominator_isolation"]
        self.assertEqual(isolation["status"], "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK")
        self.assertEqual(isolation["result"], "PASS_NO_CARD_SHRINK")
        self.assertFalse(isolation["post_ri_confirmatory_denominator_allowed"])
        self.assertEqual(isolation["ri2_instance_count"], 33)
        self.assertEqual(isolation["ri2_result_class"], "MECHANISM_DIAGNOSTIC")
        self.assertFalse(isolation["ri2_instances_enter_post_ri_confirmatory_pool"])

    def test_pre_u3_checklist_and_post_capture_order_are_complete(self):
        self.assertEqual(len(self.gov["pre_u3_freeze_checklist"]["required_before_capture"]), 9)
        self.assertTrue(self.gov["pre_u3_freeze_checklist"]["capture_before_task_definition_forbidden"])
        self.assertFalse(self.gov["pre_u3_freeze_checklist"]["executed_in_this_work_order"])
        self.assertEqual(self.gov["post_capture_pipeline_order"], ["seal_raw_bytes", "isolation_and_identity_audit",
            "materialize_candidates", "enumerate_all_rule_instances", "qualification_review",
            "confirmatory_execution_applicability_sat_card_shrink"])

    def test_all_mutation_and_shopping_paths_are_forbidden(self):
        self.assertFalse(any(self.gov["mutation_and_shopping_fences"].values()))

    def test_no_capture_effect_or_authorization_bits_are_set(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_manifest_hash_is_deterministic_and_tamper_sensitive(self):
        manifest = self.m.build_stack_manifest(self.gov)
        self.assertEqual(self.m.stack_manifest_hash(manifest), self.m.stack_manifest_hash(self.m.build_stack_manifest(self.gov)))
        altered = copy.deepcopy(manifest)
        altered["confirmatory_policy"]["PRIMARY_ENDPOINT"] = "TAMPERED"
        self.assertNotEqual(self.m.stack_manifest_hash(manifest), self.m.stack_manifest_hash(altered))

    def test_issuer_emits_registry_manifest_and_no_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.m.emit_once(Path(tmp), self.gov)
            self.assertTrue(result["sealed"])
            registry = json.loads((Path(tmp) / "post_ri_stack_registry.json").read_text(encoding="utf-8"))
            parallel = json.loads((Path(tmp) / "parallel_fence_report.json").read_text(encoding="utf-8"))
            self.assertEqual(registry["stack_id"], "VESTA-POST-RI-STACK-v1")
            self.assertFalse(parallel["U3_CAPTURE_PERFORMED"])
            self.assertFalse(parallel["SDS_ENGINE_RUN"])

    def test_manifest_hash_artifact_matches_manifest_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.m.emit_once(Path(tmp), self.gov)
            report = json.loads((Path(tmp) / "post_ri_stack_manifest_hash.json").read_text(encoding="utf-8"))
            self.assertEqual(report["sha256"], self.m.file_hash(Path(tmp) / "post_ri_stack_manifest.json"))

    def test_auditor_does_not_import_issuer_or_engines(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        forbidden = ("vesta_sds3_post_ri_stack_freeze", "vesta_sds2_support_discrimination_mechanism",
                     "vesta_sds3_ri2_natural_rule_instance_compiler")
        self.assertFalse(any(fragment in name for fragment in forbidden for name in imports))


if __name__ == "__main__":
    unittest.main()
