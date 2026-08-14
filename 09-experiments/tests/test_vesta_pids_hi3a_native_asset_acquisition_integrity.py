#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "09-experiments/scripts/vesta_pids_hi3a_native_asset_acquirer.py"
SPEC = importlib.util.spec_from_file_location("vesta_pids_hi3a_acquirer_under_test", MODULE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load HI3A acquirer")
ACQUIRER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ACQUIRER)


class HI3ANativeAssetAcquisitionTests(unittest.TestCase):
    def test_t1_entry_pin_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "p").write_text("wrong", encoding="utf-8")
            result = ACQUIRER.validate_entry_pins([{"pin_id":"P","path":"p","sha256":"0"*64}], root)
        self.assertFalse(result["all_match"])
        self.assertEqual(result["gate"], "FAIL_ENTRY_PIN_MISMATCH")

    def test_t2_unofficial_repository_url_rejected(self) -> None:
        result = ACQUIRER.validate_repository_url("https://example.org/fork.git", "ORTHRUS")
        self.assertEqual(result["status"], "REJECT")

    def test_t3_wrong_orthrus_commit_rejected(self) -> None:
        result = ACQUIRER.qualify_checkout_state({"valid_head":True,"commit":"bad","tree":"x","clean":True}, "ORTHRUS")
        self.assertIn("WRONG_ORTHRUS_COMMIT", result["reason_codes"])

    def test_t4_wrong_pidsmaker_commit_rejected(self) -> None:
        result = ACQUIRER.qualify_checkout_state({"valid_head":True,"commit":"bad","tree":"x","clean":True}, "PIDSMaker")
        self.assertIn("WRONG_PIDSMAKER_COMMIT", result["reason_codes"])

    def test_t5_incomplete_git_without_head_not_qualified(self) -> None:
        result = ACQUIRER.qualify_checkout_state({"valid_head":False,"commit":None,"tree":None,"clean":None}, "ORTHRUS")
        self.assertFalse(result["qualified"])
        self.assertIn("INVALID_OR_MISSING_HEAD", result["reason_codes"])

    def test_t6_dirty_or_mutated_checkout_rejected(self) -> None:
        dirty = ACQUIRER.qualify_checkout_state({"valid_head":True,"commit":ACQUIRER.ORTHRUS_COMMIT,"tree":ACQUIRER.ORTHRUS_TREE,"clean":False}, "ORTHRUS")
        mutated = ACQUIRER.qualify_checkout_state({"valid_head":True,"commit":ACQUIRER.ORTHRUS_COMMIT,"tree":"bad","clean":True}, "ORTHRUS")
        self.assertIn("DIRTY_CHECKOUT", dirty["reason_codes"])
        self.assertIn("SOURCE_TREE_IDENTITY_MISMATCH", mutated["reason_codes"])

    def test_t7_required_submodule_missing_is_incomplete(self) -> None:
        result = ACQUIRER.qualify_submodules([{"required":True,"present":False,"commit":None,"expected_commit":"a"}])
        self.assertFalse(result["complete"])

    def test_t8_unresolved_lfs_pointer_is_incomplete(self) -> None:
        pointer = b"version https://git-lfs.github.com/spec/v1\noid sha256:" + b"a"*64 + b"\nsize 100\n"
        result = ACQUIRER.detect_lfs_pointer(pointer)
        self.assertTrue(result["is_lfs_pointer"])
        self.assertFalse(result["resolved"])

    def test_t9_eight_of_nine_never_rounds_complete(self) -> None:
        result = ACQUIRER.cadets_completeness([{"qualified":True}]*8, required=9)
        self.assertFalse(result["complete"])
        self.assertEqual(result["qualified"], 8)

    def test_t10_duplicate_path_or_object_collision_rejected(self) -> None:
        result = ACQUIRER.detect_registry_collisions([{"asset_id":"a","path":"x","object_id":"1"},{"asset_id":"b","path":"x","object_id":"2"}])
        self.assertEqual(result["status"], "REJECT")

    def test_t11_checksum_mismatch_goes_to_quarantine(self) -> None:
        result = ACQUIRER.qualify_integrity("expected", "actual")
        self.assertEqual(result["disposition"], "QUARANTINE")

    def test_t12_partial_download_stays_staging(self) -> None:
        result = ACQUIRER.classify_download(exit_code=1, bytes_received=10, expected_complete=False)
        self.assertEqual(result["disposition"], "STAGING_PARTIAL")
        self.assertFalse(result["present"])

    def test_t13_checkpoint_missing_is_explicit_blocker(self) -> None:
        result = ACQUIRER.checkpoint_status(present=False, official_identity_match=False)
        self.assertEqual(result["gate"], "BLOCKED_OFFICIAL_CHECKPOINT_UNAVAILABLE")

    def test_t14_local_replacement_checkpoint_rejected(self) -> None:
        result = ACQUIRER.validate_checkpoint_source("LOCAL_TRAINED_REPLACEMENT")
        self.assertEqual(result["status"], "REJECT")

    def test_t15_ground_truth_semantic_read_attempt_rejected(self) -> None:
        result = ACQUIRER.authorize_operation("PARSE_GROUND_TRUTH_LABELS")
        self.assertEqual(result["status"], "REJECT")

    def test_t16_native_command_execution_attempt_rejected(self) -> None:
        result = ACQUIRER.authorize_operation("RUN_ORTHRUS")
        self.assertEqual(result["status"], "REJECT")

    def test_t17_official_archive_identity_match_admissible(self) -> None:
        result = ACQUIRER.qualify_official_archive(True, "official commit archive")
        self.assertTrue(result["admissible"])

    def test_t18_unverified_third_party_mirror_rejected(self) -> None:
        result = ACQUIRER.qualify_official_archive(False, "third-party mirror")
        self.assertFalse(result["admissible"])

    def test_t19_retry_attempts_exceed_budget_rejected(self) -> None:
        result = ACQUIRER.validate_retry_budget(4)
        self.assertEqual(result["status"], "REJECT")

    def test_t20_independent_manifest_replay_mismatch_fails(self) -> None:
        result = ACQUIRER.compare_manifests([{"sha256":"a"}], [{"sha256":"b"}])
        self.assertEqual(result["status"], "MISMATCH")

    def test_t21_u5_mutation_attempt_rejected(self) -> None:
        result = ACQUIRER.validate_immutable_hash("before", "after", "U5")
        self.assertEqual(result["status"], "REJECT")

    def test_t22_fixture_substitution_for_cadets_rejected(self) -> None:
        result = ACQUIRER.validate_dataset_source("FIXTURE_SAMPLE", "CADETS_E3")
        self.assertEqual(result["status"], "REJECT")


if __name__ == "__main__":
    unittest.main()
