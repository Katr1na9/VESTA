from .constants import BLOCKED_EXPECTATION_AMBIGUOUS


def blocked_stage_ledger() -> list[dict]:
    rows = []
    for index in range(16):
        if index < 4:
            status = "PASS"
        elif index == 4:
            status = BLOCKED_EXPECTATION_AMBIGUOUS
        else:
            status = "NOT_EXECUTED"
        rows.append({"stage": f"R{index}", "status": status})
    return rows

