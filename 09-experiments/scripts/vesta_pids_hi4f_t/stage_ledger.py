from __future__ import annotations


def blocked_stage_ledger() -> dict:
    return {"S0": "PASS", "S1": "PASS", "S2": "PASS", "S3": "TRACK_F_F0_F6_EXECUTED", "S4": "PRE_HT2_SEALED", "S5": "HT2_BATCH_REJECTED_FAIL_CLOSED", "S6": "NOT_EXECUTED", "S7": "NO_BACKFLOW_HASH_CHECK_PASS", "S8": "F7_NOT_SEALED", "S9": "BLOCKER_REPLAY_ONLY", "S10": "SUCCESS_B_SEALED"}
