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
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_u4_post_t0_held_out_controlled_naturalistic_capture.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u4_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u4-post-t0-held-out-controlled-naturalistic-capture-v0.1.json"
U3_UNIT = "SDS3U3-POSTRI-CTRL-BLOCK-0001"
HISTORICAL_CTRL = "SDS3U2-CTRL-BLOCK-0001"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_u4", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def imports_in(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    return imports


class SDS3U4PostT0CaptureTests(unittest.TestCase):
    """All tests are capture-free; only the authorized CLI may create U4 raw bytes."""

    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_all_hard_pins_match_and_t0_is_exact(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 15)
        self.assertEqual(self.gov["authoritative_t0"], "2026-08-04T23:25:54.9824079+08:00")

    def test_t1_is_timezone_explicit_and_strictly_after_t0(self):
        t0 = datetime.fromisoformat(self.gov["authoritative_t0"])
        t1 = datetime.fromisoformat(self.gov["freeze_timestamp"])
        self.assertIsNotNone(t1.utcoffset())
        self.assertGreater(t1, t0)
        self.assertEqual(self.gov["timeline_authority"], "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY")
        self.assertFalse(self.gov["results_observed_before_protocol_freeze"])

    def test_nine_protocol_objects_are_complete_and_hash_pinned(self):
        validation = self.m.validate_protocol_freeze(self.gov)
        self.assertTrue(validation["frozen_before_capture"])
        self.assertTrue(validation["hashes_match"])
        self.assertEqual(len(validation["required"]), 9)

    def test_new_identity_is_distinct_and_one_capture_one_block(self):
        capture = self.gov["capture"]
        self.assertEqual(capture["unit_id"], "SDS3U4-POSTT0-CTRL-BLOCK-0001")
        self.assertNotIn(capture["unit_id"], {U3_UNIT, HISTORICAL_CTRL})
        self.assertEqual(capture["attempts_allowed"], 1)
        self.assertTrue(capture["post_t0_only"])
        self.assertTrue(capture["one_capture_one_block_fixed_before_capture"])
        self.assertEqual(capture["recapture_policy"], "FORBIDDEN")

    def test_guard_is_fail_closed_without_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            raw, marker = base / "raw.jsonl", base / "marker.json"
            self.m.validate_capture_guard(raw, marker)
            marker.write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "ATTEMPT_ALREADY_RECORDED"):
                self.m.validate_capture_guard(raw, marker)
            marker.unlink()
            raw.write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "RAW_PATH_ALREADY_EXISTS"):
                self.m.validate_capture_guard(raw, marker)

    def test_synthetic_metadata_build_is_capture_free(self):
        rows = [{"event_ordinal": 1, "observed_at_ns": 1, "event_family": "open",
                 "attributes": {"path": "u4_payload.txt", "mode": "w"}, "contains_ground_truth": False}]
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "synthetic.jsonl"
            raw.write_bytes(b"".join(self.m.blob(row) for row in rows))
            record = self.m.synthetic_capture_record(
                self.gov, raw, "2026-08-04T16:00:00+00:00", "2026-08-04T16:00:01+00:00"
            )
            with mock.patch.object(self.m, "perform_single_capture", side_effect=AssertionError("capture forbidden in tests")):
                artifacts = self.m.build_artifacts(self.gov, record, self.m.validate_pins(self.gov), False)
        self.assertEqual(artifacts["acquired_unit_identity.json"]["event_count"], 1)
        self.assertFalse(artifacts["effect_non_evaluation_report.json"]["SDS_ENGINE_RUN"])

    def test_all_noncontinuation_and_authorization_bits_are_false(self):
        self.assertFalse(any(self.gov["noncontinuation"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_u3_nonreuse_is_explicit(self):
        pin = self.gov["u3_nonreuse"]
        self.assertTrue(pin["U3_RAW_REUSE_FOR_U4_FORBIDDEN"])
        self.assertTrue(pin["U3_CONFIRMATORY_REHABILITATION_FORBIDDEN"])
        self.assertEqual(pin["u3_unit_id"], U3_UNIT)
        self.assertNotEqual(self.gov["capture"]["raw_output_path"], pin["u3_raw_path"])

    def test_auditor_never_imports_issuer_or_science_engines(self):
        issuer_imports = imports_in(SCRIPT)
        auditor_imports = imports_in(AUDITOR)
        forbidden = ("finite_domain", "mindiff", "sds2_support_discrimination", "ri2_natural_rule_instance")
        self.assertFalse(any(any(token in name for token in forbidden) for name in issuer_imports))
        self.assertFalse(any(name.endswith("vesta_sds3_u4_post_t0_held_out_controlled_naturalistic_capture") for name in auditor_imports))

    def test_tests_do_not_invoke_real_capture(self):
        tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
        calls = [node.func.attr for node in ast.walk(tree)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
        self.assertNotIn("perform_single_capture", calls)
        self.assertNotIn("capture_worker", calls)
        self.assertNotIn("finalize", calls)


if __name__ == "__main__":
    unittest.main()
