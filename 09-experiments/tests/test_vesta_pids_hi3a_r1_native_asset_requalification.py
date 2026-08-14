#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "09-experiments/scripts/vesta_pids_hi3a_r1_native_asset_requalifier.py"
SPEC = importlib.util.spec_from_file_location("vesta_pids_hi3a_r1_under_test", MODULE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load HI3A-R1 requalifier")
R1 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R1)


class HI3AR1Tests(unittest.TestCase):
    def test_t1_entry_pin_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x"
            p.write_bytes(b"wrong")
            result = R1.validate_entry_pins([{"pin_id":"x","path":"x","sha256":"0"*64}], Path(tmp))
        self.assertFalse(result["all_match"])

    def test_t2_exact_13_admitted_without_old_credit(self) -> None:
        rows = [{"present":True,"byte_identity_match":True,"git_identity_match":True,"partial":False} for _ in range(13)]
        result = R1.admit_requalification_inputs(rows)
        self.assertEqual(result["eligible"], 13)
        self.assertFalse(result["old_qualification_credit_reused"])

    def test_t3_missing_asset_blocks_without_network(self) -> None:
        result = R1.admit_requalification_inputs([{"present":False,"byte_identity_match":False,"git_identity_match":True,"partial":False}])
        self.assertEqual(result["gate"], "BLOCKED_REQUALIFICATION_INPUT_BYTES_UNAVAILABLE")
        self.assertFalse(result["network_attempted"])

    def test_t4_changed_sha_blocks_without_substitution(self) -> None:
        result = R1.admit_requalification_inputs([{"present":True,"byte_identity_match":False,"git_identity_match":True,"partial":False}])
        self.assertEqual(result["gate"], "BLOCKED_REQUALIFICATION_INPUT_IDENTITY_MISMATCH")
        self.assertFalse(result["substitution_attempted"])

    def test_t5_old_readiness_credit_rejected(self) -> None:
        self.assertEqual(R1.authorize_old_artifact_use("readiness_verdict")["status"], "REJECT")

    def test_t6_polluted_output_copy_rejected(self) -> None:
        self.assertEqual(R1.authorize_old_artifact_use("semantic_scan_output")["status"], "REJECT")

    def test_t7_sentinel_never_returned_by_opaque_handler(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Ground_Truth"
            root.mkdir()
            p = root / "readme.md"
            p.write_bytes(b"VESTA_GT_SENTINEL_MUST_NOT_LEAK")
            h = R1.GroundTruthOpaqueMetadataHandler([root])
            result = h.hash_opaque_file(p)
        self.assertNotIn("VESTA_GT_SENTINEL_MUST_NOT_LEAK", str(result))

    def test_t8_gt_files_return_metadata_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Ground_Truth"
            root.mkdir()
            for name in ["a.json","b.yaml","c.md","d.txt"]:
                (root / name).write_bytes(b"secret")
            rows = R1.GroundTruthOpaqueMetadataHandler([root]).enumerate_metadata(root)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(set(r).isdisjoint(R1.FORBIDDEN_OUTPUT_FIELDS) for r in rows))

    def test_t9_generic_scanner_rejected_before_open(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Ground_Truth"
            root.mkdir()
            h = R1.GroundTruthOpaqueMetadataHandler([root])
            result = h.authorize_generic_scanner(root / "x")
        self.assertEqual(result["status"], "REJECT_PRE_OPEN")

    def test_t10_search_subprocesses_rejected(self) -> None:
        for exe in ["rg","grep","findstr","Select-String"]:
            self.assertEqual(R1.authorize_subprocess(exe, "GT_OPAQUE")["status"], "REJECT")

    def test_t11_preview_subprocesses_rejected(self) -> None:
        for exe in ["cat","type","Get-Content","head","tail"]:
            self.assertEqual(R1.authorize_subprocess(exe, "GT_OPAQUE")["status"], "REJECT")

    def test_t12_text_decode_and_line_iteration_rejected(self) -> None:
        for op in ["READ_TEXT","DECODE","LINE_ITERATION"]:
            self.assertEqual(R1.authorize_gt_operation(op)["status"], "REJECT")

    def test_t13_opaque_hasher_returns_digest_and_size_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Ground_Truth"
            root.mkdir()
            p = root / "x"
            p.write_bytes(b"abc")
            result = R1.GroundTruthOpaqueMetadataHandler([root]).hash_opaque_file(p)
        self.assertEqual(result["byte_count"], 3)
        self.assertEqual(len(result["sha256"]), 64)
        self.assertTrue(set(result).isdisjoint(R1.FORBIDDEN_OUTPUT_FIELDS))

    def test_t14_gt_exception_is_sanitized(self) -> None:
        result = R1.sanitize_gt_exception("X", "a", "PATH_ENUMERATE", ValueError("source excerpt secret"))
        self.assertNotIn("secret", str(result))
        self.assertEqual(set(result), {"error_code","asset_id","relative_path","operation_enum","exception_class"})

    def test_t15_stdout_stderr_sentinel_is_hard_fail(self) -> None:
        self.assertEqual(R1.semantic_leakage_lint("VESTA_GT_SENTINEL_MUST_NOT_LEAK")["status"], "HARD_FAIL")

    def test_t16_packet_sentinel_is_hard_fail(self) -> None:
        self.assertEqual(R1.semantic_leakage_lint("packet VESTA_GT_SENTINEL_MUST_NOT_LEAK")["status"], "HARD_FAIL")

    def test_t17_forbidden_output_fields_rejected(self) -> None:
        for field in R1.FORBIDDEN_OUTPUT_FIELDS:
            self.assertEqual(R1.validate_gt_output_schema({field:"x"})["status"], "REJECT")

    def test_t18_symlink_into_gt_is_opaque(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "Ground_Truth"
            root.mkdir()
            alias = base / "alias"
            try:
                os.symlink(root, alias, target_is_directory=True)
            except OSError:
                self.skipTest("symlink privilege unavailable")
            h = R1.GroundTruthOpaqueMetadataHandler([root])
            self.assertEqual(h.classify_path(alias / "x"), "GT_OPAQUE")

    def test_t19_case_and_separator_alias_classified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Ground_Truth"
            root.mkdir()
            h = R1.GroundTruthOpaqueMetadataHandler([root])
            candidate = str(root / "x").replace(os.sep, "/")
            self.assertEqual(h.classify_path(candidate), "GT_OPAQUE")

    def test_t20_cadets_nine_of_nine_exact(self) -> None:
        result = R1.cadets_completeness([{"present":True,"byte_identity_match":True} for _ in range(9)])
        self.assertTrue(result["complete"])
        self.assertEqual(result["qualified"], 9)

    def test_t21_checkpoint_deserialization_rejected(self) -> None:
        self.assertEqual(R1.authorize_checkpoint_operation("DESERIALIZE")["status"], "REJECT")

    def test_t22_native_execution_rejected(self) -> None:
        self.assertEqual(R1.authorize_operation("RUN_ORTHRUS")["status"], "REJECT")

    def test_t23_hi2_real_path_rejected(self) -> None:
        self.assertEqual(R1.authorize_operation("HI2_REAL_PATH_ADAPTER")["status"], "REJECT")

    def test_t24_network_access_rejected(self) -> None:
        self.assertEqual(R1.authorize_operation("NETWORK_DOWNLOAD")["status"], "REJECT")

    def test_t25_verifier_import_policy(self) -> None:
        self.assertTrue(R1.verifier_import_policy(["hashlib","json","pathlib"])["pass"])
        self.assertFalse(R1.verifier_import_policy(["vesta_pids_hi3a_r1_native_asset_requalifier"])["pass"])

    def test_t26_manifest_replay_mismatch_fails(self) -> None:
        self.assertEqual(R1.compare_manifests([{"sha256":"a"}],[{"sha256":"b"}])["status"], "MISMATCH")

    def test_t27_u5_mutation_rejected(self) -> None:
        self.assertEqual(R1.authorize_mutation("U5")["status"], "REJECT")

    def test_t28_old_failure_package_mutation_rejected(self) -> None:
        self.assertEqual(R1.authorize_mutation("HI3A_V01")["status"], "REJECT")


if __name__ == "__main__":
    unittest.main()
