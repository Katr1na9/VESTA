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
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_post_ri_pre_u4_freeze_reaffirmation.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_post_ri_pre_u4_freeze_reaffirmation_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-post-ri-pre-u4-freeze-reaffirmation-v0.1.json"
ISO_GATE = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1/sds3_iso_postri_gate_decision.json"
ISO_TIMELINE = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1/timeline_integrity_report.json"
PSF_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-post-ri-stack-freeze-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_pre_u4_reaffirmation", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3PostRIPreU4FreezeReaffirmationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_all_entry_pins_match_and_prior_rejection_is_preserved(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 16)
        gate = json.loads(ISO_GATE.read_text(encoding="utf-8"))
        timeline = json.loads(ISO_TIMELINE.read_text(encoding="utf-8"))
        self.assertEqual(gate["SUCCESS_CRITERION"], "SUCCESS-B")
        self.assertEqual(gate["SDS3_ISO_POSTRI_GATE"], "ISOLATION_REJECTED")
        self.assertEqual(gate["N_CONFIRMATORY_UNITS_REGISTERED"], 0)
        self.assertEqual(timeline["failure_code"], "STACK_DECLARED_FREEZE_NOT_BEFORE_U3_PROTOCOL_FREEZE")

    def test_t0_is_timezone_explicit_strictly_after_iso_and_not_backfilled(self):
        t0 = datetime.fromisoformat(self.gov["authoritative_freeze_declaration_time"])
        work_order_start = datetime.fromisoformat(self.gov["work_order_started_at"])
        u3_capture = datetime.fromisoformat(self.gov["historical_timeline"]["u3_capture_at"])
        self.assertIsNotNone(t0.utcoffset())
        self.assertEqual(self.gov["iso_postri_accept_order_evidence"], "ACCEPT_PRECEDES_THIS_WORK_ORDER")
        self.assertGreater(t0, work_order_start)
        self.assertGreater(t0, u3_capture)
        self.assertEqual(self.gov["t0_assignment_rule"], "ACTUAL_GOVERNANCE_FREEZE_WALL_CLOCK_NOT_BACKDATED")
        self.assertEqual(self.gov["applies_to"], "FUTURE_CAPTURES_ONLY")

    def test_historical_psf_timestamp_is_byte_pinned_and_unrewritten(self):
        psf = json.loads(PSF_GOV.read_text(encoding="utf-8"))
        self.assertEqual(psf["frozen_at"], "2026-08-04T23:00:00+08:00")
        self.assertEqual(self.gov["historical_timeline"]["psf_declared_frozen_at"], psf["frozen_at"])
        self.assertFalse(self.gov["fences"]["PSF_HISTORICAL_DECLARED_TIMESTAMP_REWRITTEN"])
        self.assertFalse(self.gov["fences"]["FILE_MTIME_USED_TO_OVERRIDE_DECLARED_TIMELINE"])

    def test_stack_identity_and_component_hashes_are_unchanged(self):
        self.assertEqual(self.gov["stack_id"], "VESTA-POST-RI-STACK-v1")
        self.assertEqual(self.gov["stack_manifest_hash"], "6731b3ca7e08201adbc0f976fc9bfac5c2343f011961ebe9fdb7ce3ec2048816")
        self.assertFalse(self.gov["STACK_CONTENT_CHANGED"])
        expected = {
            "SDS2-EXE": "163eaf08528f1519f53b1979d8dc9a79028842e19dcfcf2dc95cb37d5cae2349",
            "SDS2-VER": "3f8f5ea1b8568fcda2faebafaea5ac59366d422e7d38bdfef263df93272f18f5",
            "RI2-EXE": "b47b621178bb2cc74be17aa0edc9dc4542c738ce949d0d750d07f8ea1504051b",
            "RI2-VER": "faeadb71339772807791dc110f2dbfc9adab01825f087447d0d3cf24f43527a2",
        }
        self.assertEqual({p["pin_id"]: p["sha256"] for p in self.gov["entry_pins"] if p["pin_id"] in expected}, expected)

    def test_u3_nonrehabilitation_is_permanent_and_capture_credit_stays_false(self):
        pin = self.gov["u3_nonrehabilitation"]
        self.assertTrue(pin["U3_CONFIRMATORY_REHABILITATION_FORBIDDEN"])
        self.assertTrue(pin["U3_RAW_REUSE_FOR_U4_FORBIDDEN"])
        self.assertTrue(pin["U3_BLOCK_RECUT_FORBIDDEN"])
        self.assertTrue(pin["U3_RENAME_REREGISTER_FORBIDDEN"])
        self.assertEqual(pin["status"], ["ACQUIRED_CLEAN", "ISOLATION_REJECTED_TIMELINE"])
        self.assertFalse(pin["POST_RI_CONFIRMATORY_CREDIT"])

    def test_future_order_is_declared_without_u4_execution(self):
        order = self.gov["future_timeline_constraints"]
        self.assertEqual(order["required_order"], ["T0", "T1_U4_PROTOCOL_FREEZE", "T2_U4_CAPTURE", "T3_U4_RAW_SEAL"])
        self.assertTrue(order["U4_PROTOCOL_FREEZE_MUST_BE_AFTER_T0"])
        self.assertTrue(order["U4_CAPTURE_MUST_BE_AFTER_PROTOCOL_FREEZE"])
        self.assertFalse(self.gov["fences"]["U4_PROTOCOL_FREEZE_PERFORMED"])
        self.assertFalse(self.gov["fences"]["U4_CAPTURE_PERFORMED"])

    def test_all_execution_mutation_and_authorization_bits_are_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))
        self.assertFalse(self.gov["results_observed_before_freeze"])

    def test_emission_is_deterministic_and_contains_only_declarative_artifacts(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.m.emit_once(Path(a), self.gov)
            self.m.emit_once(Path(b), self.gov)
            self.assertEqual(self.m.directory_digest(Path(a)), self.m.directory_digest(Path(b)))
            declaration = json.loads((Path(a) / "authoritative_freeze_declaration.json").read_text(encoding="utf-8"))
            fences = json.loads((Path(a) / "parallel_fence_report.json").read_text(encoding="utf-8"))
            self.assertEqual(declaration["T0"], self.gov["authoritative_freeze_declaration_time"])
            self.assertEqual(declaration["applies_to"], "FUTURE_CAPTURES_ONLY")
            self.assertFalse(fences["U4_CAPTURE_PERFORMED"])
            self.assertFalse(fences["SDS_ENGINE_RUN"])

    def test_pin_validation_is_tamper_sensitive(self):
        altered = copy.deepcopy(self.gov)
        altered["entry_pins"][0]["sha256"] = "0" * 64
        self.assertFalse(self.m.validate_pins(altered)["all_match"])

    def test_auditor_is_independent_and_does_not_import_issuer_or_engines(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        forbidden = ("vesta_sds3_post_ri_pre_u4_freeze_reaffirmation",
                     "vesta_sds2_support_discrimination_mechanism",
                     "vesta_sds3_ri2_natural_rule_instance_compiler")
        self.assertFalse(any(fragment in name for fragment in forbidden for name in imports))


if __name__ == "__main__":
    unittest.main()
