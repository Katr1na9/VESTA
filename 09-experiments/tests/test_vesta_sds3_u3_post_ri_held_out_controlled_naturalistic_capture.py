import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_u3_post_ri_held_out_controlled_naturalistic_capture.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u3_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u3-post-ri-held-out-controlled-naturalistic-capture-v0.1.json"
HISTORICAL_BLOCK = "SDS3U2-CTRL-BLOCK-0001"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_u3", SCRIPT)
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


class SDS3U3PostRICaptureTests(unittest.TestCase):
    """All tests are capture-free; the single real capture is CLI-only."""

    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_all_entry_and_stack_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["mismatch_count"], 0)
        self.assertGreaterEqual(report["pin_count"], 15)

    def test_stack_and_pre_capture_protocols_are_frozen(self):
        self.assertEqual(self.gov["stack_id"], "VESTA-POST-RI-STACK-v1")
        self.assertEqual(
            self.gov["stack_manifest_hash"],
            "6731b3ca7e08201adbc0f976fc9bfac5c2343f011961ebe9fdb7ce3ec2048816",
        )
        self.assertFalse(self.gov["results_observed_before_protocol_freeze"])
        required = {
            "capture_protocol",
            "sensor_coverage_retention_schema",
            "block_partition_protocol",
            "candidate_generation_protocol",
            "candidate_domain_boundary",
            "natural_schema_bindings",
            "i_ctrl_and_ri2_compiler_version",
            "instance_enumeration_protocol",
            "primary_endpoint_CARD_SHRINK",
        }
        self.assertEqual(set(self.gov["required_before_capture"]), required)
        self.assertTrue(all(name in self.gov["protocols"] for name in required))
        self.assertTrue(all(self.gov["protocol_hashes"][name] for name in required))

    def test_new_identity_and_one_capture_one_block_are_fixed(self):
        capture = self.gov["capture"]
        self.assertEqual(capture["unit_id"], "SDS3U3-POSTRI-CTRL-BLOCK-0001")
        self.assertNotEqual(capture["unit_id"], HISTORICAL_BLOCK)
        self.assertEqual(capture["attempts_allowed"], 1)
        self.assertTrue(capture["post_stack_freeze_only"])
        self.assertTrue(capture["one_capture_one_block_fixed_before_capture"])
        self.assertEqual(capture["recapture_policy"], "FORBIDDEN")
        self.assertEqual(capture["keep_drop_conditioned_on_sds"], "FORBIDDEN")

    def test_guard_fails_closed_without_invoking_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            raw, marker = base / "raw.jsonl", base / "attempt.json"
            self.m.validate_capture_guard(raw, marker)
            marker.write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "CAPTURE_ATTEMPT_ALREADY_RECORDED"):
                self.m.validate_capture_guard(raw, marker)
            marker.unlink()
            raw.write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "CAPTURE_RAW_PATH_ALREADY_EXISTS"):
                self.m.validate_capture_guard(raw, marker)

    def test_synthetic_metadata_pipeline_never_calls_real_capture(self):
        rows = [
            {
                "event_ordinal": 1,
                "observed_at_ns": 1,
                "event_family": "open",
                "attributes": {"path": "payload.txt", "mode": "w"},
                "contains_ground_truth": False,
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "synthetic.jsonl"
            raw.write_bytes(b"".join(self.m.blob(row) for row in rows))
            capture = self.m.synthetic_capture_record(self.gov, raw, "2026-08-04T00:00:00+00:00")
            with mock.patch.object(self.m, "perform_single_capture", side_effect=AssertionError("capture forbidden in tests")):
                artifacts = self.m.build_artifacts(
                    self.gov, capture, self.m.validate_pins(self.gov), reproducibility_verified=False
                )
        self.assertEqual(artifacts["acquired_unit_identity.json"]["event_count"], 1)
        self.assertFalse(artifacts["effect_non_evaluation_report.json"]["SDS_ENGINE_RUN"])

    def test_all_noncontinuation_and_authorization_bits_are_false(self):
        self.assertFalse(any(self.gov["noncontinuation"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_issuer_and_auditor_do_not_import_science_engine_or_each_other(self):
        issuer_imports = imports_in(SCRIPT)
        auditor_imports = imports_in(AUDITOR)
        forbidden = ("finite_domain", "mindiff", "sds2_support_discrimination", "ri2_natural_rule_instance")
        self.assertFalse(any(any(token in name for token in forbidden) for name in issuer_imports))
        self.assertFalse(any(name.endswith("vesta_sds3_u3_post_ri_held_out_controlled_naturalistic_capture") for name in auditor_imports))

    def test_tests_do_not_invoke_real_capture(self):
        tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
        calls = [
            node.func.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        ]
        self.assertNotIn("perform_single_capture", calls)
        self.assertNotIn("capture_worker", calls)
        self.assertNotIn("finalize", calls)


if __name__ == "__main__":
    unittest.main()
