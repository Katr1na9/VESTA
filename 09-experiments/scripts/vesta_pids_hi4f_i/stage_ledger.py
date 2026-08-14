def initial_stage_ledger() -> dict:
    return {
        "F0": {"status": "NOT_EXECUTED"},
        "F1": {"status": "NOT_EXECUTED"},
        "F2": {"status": "NOT_EXECUTED"},
        "F3": {"status": "NOT_EXECUTED"},
        "F4": {"status": "NOT_EXECUTED", "completed_before": "F5"},
        "F5": {"status": "NOT_EXECUTED"},
        "F6_INPUT_PREPARATION": {"status": "NOT_EXECUTED"},
        "F7": {"status": "NOT_EXECUTED_SEPARATE_INTEGRATION_REQUIRED"},
        "F8": {"status": "NOT_EXECUTED_FORBIDDEN_BY_WORK_ORDER"},
    }

