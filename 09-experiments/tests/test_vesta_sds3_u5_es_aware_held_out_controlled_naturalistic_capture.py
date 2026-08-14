import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_u5_es_aware_held_out_controlled_naturalistic_capture.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u5_capture_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-es-aware-held-out-controlled-naturalistic-capture-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_u5_capture", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class U5CaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_23_pins_match_and_protocol_identity_is_exact(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 23)
        self.assertEqual(self.gov["protocol_package_sha256"], "76d5fc91f22bc02d951babcd5bb7e3f6393d0ca5200ce7e09de23d41f54720bb")

    def test_governance_is_frozen_before_capture(self):
        frozen = datetime.fromisoformat(self.gov["governance_frozen_at"])
        t1 = datetime.fromisoformat(self.gov["T1_PROTOCOL_FREEZE"])
        self.assertGreater(frozen, t1)
        self.assertFalse(self.gov["results_observed_before_capture_decision"])
        self.assertFalse(self.gov["capture_marker_or_raw_present_at_freeze"])

    def test_reserved_identity_is_new_and_single_attempt(self):
        capture = self.gov["capture"]
        self.assertEqual(capture["unit_id"], "SDS3U5-ESAWARE-CTRL-BLOCK-0001")
        self.assertEqual(capture["attempts_allowed"], 1)
        self.assertNotIn(capture["unit_id"], self.gov["historical_nonreuse"]["forbidden_unit_ids"])

    def test_guard_refuses_marker_or_raw(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp); raw = base / "raw.jsonl"; marker = base / "marker.json"
            self.m.validate_capture_guard(raw, marker)
            marker.write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "ATTEMPT_ALREADY_RECORDED"):
                self.m.validate_capture_guard(raw, marker)
            marker.unlink(); raw.write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "RAW_PATH_ALREADY_EXISTS"):
                self.m.validate_capture_guard(raw, marker)

    def test_sensor_and_workload_cover_registered_families(self):
        self.assertEqual(set(self.gov["sensor"]["event_families"]), {"open","os.listdir","os.mkdir","os.rename","os.remove","shutil.copyfile","subprocess.Popen"})
        self.assertEqual(len(self.gov["workload_steps"]), 8)
        self.assertFalse(self.gov["sensor"]["contains_ground_truth"])

    def test_es_annotations_are_predeclared_and_incomplete_honestly(self):
        self.assertTrue(self.gov["predeclared_es_annotations"])
        self.assertTrue(all(row["provenance_class"] == "PRECAPTURE_SCENARIO_DECLARATION" for row in self.gov["predeclared_es_annotations"]))
        policy = self.gov["es_annotation_policy"]
        self.assertEqual(policy["silent_defaults"], "FORBIDDEN")
        self.assertTrue(policy["missing_fields_allowed_without_retry"])
        self.assertFalse(policy["complete_explanation_unit_claimed"])

    def test_prior_use_scan_is_capture_free_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw.jsonl"; marker = Path(tmp) / "marker.json"
            report = self.m.pre_capture_prior_use_scan(self.gov, raw, marker)
            if self.m.RAW.is_file() or self.m.MARKER.is_file():
                # After the one authorized capture, a fresh pre-capture scan must
                # reject the already-used reserved identity without writing bytes.
                self.assertFalse(report["pass"])
                self.assertFalse(report["checks"]["reserved_unit_id_unused"])
                self.assertTrue(report["existing_subject_paths"])
            else:
                self.assertTrue(report["pass"])
            self.assertFalse(report["counts_as_capture_attempt"])
            self.assertFalse(raw.exists()); self.assertFalse(marker.exists())

    def test_synthetic_metadata_build_never_invokes_capture(self):
        rows = [{"event_ordinal":1,"observed_at_ns":1,"event_family":"open","attributes":{"path":"u5_payload.txt"},"contains_ground_truth":False}]
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw.jsonl"; raw.write_bytes(b"".join(self.m.blob(row) for row in rows))
            record = self.m.synthetic_capture_record(self.gov, raw, "2026-08-05T13:00:00+00:00", "2026-08-05T13:00:01+00:00")
            with mock.patch.object(self.m, "perform_single_capture", side_effect=AssertionError("capture forbidden in tests")):
                artifacts = self.m.build_artifacts(self.gov, record, self.m.validate_pins(self.gov), verified=False)
        self.assertEqual(artifacts["capture_identity.json"]["event_count"], 1)
        self.assertFalse(artifacts["parallel_fence_report.json"]["SDS_ENGINE_RUN"])

    def test_all_analysis_and_authorization_bits_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_tests_do_not_call_capture_entrypoints(self):
        tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
        calls = [node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
        self.assertNotIn("perform_single_capture", calls)
        self.assertNotIn("capture_worker", calls)
        self.assertNotIn("capture_once", calls)

    def test_auditor_is_independent_of_issuer_and_engines(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8")); names=[]
        for node in ast.walk(tree):
            if isinstance(node, ast.Import): names.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module: names.append(node.module)
        forbidden=("vesta_sds3_u5_es_aware_held_out_controlled_naturalistic_capture","vesta_sds3_es4_es_aware_candidate_generator","vesta_sds3_es2_explanation_unit_compiler","vesta_sds2_support_discrimination_mechanism")
        self.assertFalse(any(token in name for token in forbidden for name in names))


if __name__ == "__main__":
    unittest.main()
