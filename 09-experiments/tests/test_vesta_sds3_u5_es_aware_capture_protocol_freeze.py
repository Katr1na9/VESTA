import ast
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_u5_es_aware_capture_protocol_freeze.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u5_es_aware_capture_protocol_freeze_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-es-aware-capture-protocol-freeze-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_u5_protocol_freeze", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class U5ProtocolFreezeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_governance_precedes_results_and_28_pins_match(self):
        self.assertFalse(self.gov["results_observed_before_protocol_freeze"])
        self.assertFalse(self.gov["future_u5_bytes_observed_before_protocol_freeze"])
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 28)

    def test_t0_is_sourced_and_t1_is_strictly_after(self):
        t0 = datetime.fromisoformat(self.gov["authoritative_t0"]["timestamp"])
        t1 = datetime.fromisoformat(self.gov["frozen_at_t1"])
        self.assertIsNotNone(t0.utcoffset())
        self.assertIsNotNone(t1.utcoffset())
        self.assertGreater(t1, t0)
        self.assertFalse(self.gov["authoritative_t0"]["backdated_or_invented"])
        self.assertFalse(self.gov["authoritative_t0"]["rehabilitates_prior_capture"])

    def test_stack_identity_is_unchanged(self):
        self.assertEqual(self.gov["stack_id_at_t1"], "VESTA-ES-AWARE-STACK-v1")
        self.assertEqual(self.gov["stack_manifest_hash_at_t1"], "702467c5fe2ec5f1338f14b0ca364f5284d06a820d9a30f69c2ca64144e9b2aa")
        self.assertFalse(self.gov["fences"]["STACK_CONTENT_CHANGED"])

    def test_capture_protocol_is_single_attempt_and_no_retry(self):
        protocol = self.gov["capture_protocol"]
        self.assertEqual(protocol["attempts_allowed"], 1)
        self.assertEqual(protocol["route"], "NEW_CONTROLLED_NATURALISTIC_CAPTURE_ONLY")
        self.assertEqual(protocol["recapture_on_failure_or_outcome"], "FORBIDDEN")
        self.assertEqual(protocol["retry_conditioned_on_es_completeness"], "FORBIDDEN")
        self.assertEqual(protocol["retry_conditioned_on_competition_sets"], "FORBIDDEN")

    def test_sensor_scope_and_completeness_ceiling_are_explicit(self):
        sensor = self.gov["sensor_coverage_retention_schema"]
        self.assertFalse(sensor["completeness_claimed"])
        self.assertIn("open_world_complete", sensor["excluded_or_unclaimed"])
        self.assertEqual(sensor["retention"], "IMMUTABLE_BY_CONVENTION_AFTER_SHA256_SEAL")

    def test_one_capture_one_new_block(self):
        block = self.gov["block_partition_protocol"]
        self.assertTrue(block["ONE_CAPTURE_ONE_BLOCK_FIXED_BEFORE_CAPTURE"])
        self.assertEqual(block["reserved_unit_id"], "SDS3U5-ESAWARE-CTRL-BLOCK-0001")
        self.assertNotIn(block["reserved_unit_id"], self.gov["historical_nonreuse"]["forbidden_unit_ids"])

    def test_es_fields_require_provenance_and_fail_closed(self):
        fields = self.gov["es_aware_field_acquisition_protocol"]
        self.assertEqual(len(fields["required_fields"]), 13)
        self.assertTrue(fields["field_provenance_record_required"])
        self.assertEqual(fields["silent_defaults"], "FORBIDDEN")
        self.assertEqual(fields["outcome_conditioned_field_generation"], "FORBIDDEN")
        self.assertEqual(fields["missing_required_field_action"], "INCOMPLETE_FAIL_CLOSED")

    def test_analysis_versions_and_channel_ceiling_are_pinned(self):
        versions = self.gov["pinned_analysis_versions"]
        self.assertEqual(versions["candidate_generation_protocol_id"], "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1")
        self.assertEqual(versions["competition_set_protocol_id"], "VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1")
        self.assertEqual(set(versions["EVALUABLE_CHANNELS"]), {"C1", "C2", "C4"})
        self.assertEqual(versions["C3_EFFECT"], "FORBIDDEN_NO_EFFECT")
        self.assertTrue(versions["NO_FIFTH_CHANNEL"])

    def test_historical_units_and_hashes_are_nonreuse_only(self):
        nonreuse = self.gov["historical_nonreuse"]
        self.assertIn("SDS3U4-POSTT0-CTRL-BLOCK-0001", nonreuse["forbidden_unit_ids"])
        self.assertIn("SDS3U3-POSTRI-CTRL-BLOCK-0001", nonreuse["forbidden_unit_ids"])
        self.assertEqual(nonreuse["reuse_recut_rename_reregister"], "FORBIDDEN")

    def test_all_retry_shopping_and_execution_bits_are_closed(self):
        self.assertFalse(any(self.gov["anti_retry_and_shopping_fences"].values()))
        self.assertFalse(any(self.gov["fences"].values()))

    def test_protocol_freeze_does_not_authorize_downstream(self):
        auth = self.gov["authorization"]
        self.assertTrue(auth["PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_WORK_ORDER"])
        self.assertFalse(any(v for k, v in auth.items() if k != "PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_WORK_ORDER"))

    def test_protocol_package_hash_is_deterministic_and_tamper_sensitive(self):
        package = self.m.build_protocol_package(self.gov)
        self.assertEqual(self.m.protocol_package_hash(package), self.m.protocol_package_hash(self.m.build_protocol_package(self.gov)))
        altered = copy.deepcopy(package)
        altered["capture_protocol"]["attempts_allowed"] = 2
        self.assertNotEqual(self.m.protocol_package_hash(package), self.m.protocol_package_hash(altered))

    def test_issuer_emits_required_declarations_without_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.m.emit_once(Path(tmp), self.gov)
            self.assertTrue(result["sealed"])
            declaration = json.loads((Path(tmp) / "u5_protocol_freeze_declaration.json").read_text(encoding="utf-8"))
            parallel = json.loads((Path(tmp) / "parallel_fence_report.json").read_text(encoding="utf-8"))
            self.assertTrue(declaration["T1_AFTER_T0"])
            self.assertFalse(parallel["U5_CAPTURE_PERFORMED"])
            self.assertFalse(parallel["SDS_ENGINE_RUN"])

    def test_independent_auditor_does_not_import_issuer_or_engines(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        forbidden = ("vesta_sds3_u5_es_aware_capture_protocol_freeze", "vesta_sds3_es4_es_aware_candidate_generator",
                     "vesta_sds3_es2_explanation_unit_compiler", "vesta_sds2_support_discrimination_mechanism")
        self.assertFalse(any(fragment in name for fragment in forbidden for name in imports))


if __name__ == "__main__":
    unittest.main()
