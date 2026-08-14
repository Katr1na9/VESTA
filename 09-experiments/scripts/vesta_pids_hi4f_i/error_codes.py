class ContractError(ValueError):
    """Fail-closed Track F contract violation."""

    def __init__(self, code: str, field_path: str = "$", detail: str = "") -> None:
        self.code = code
        self.field_path = field_path
        self.detail = detail
        super().__init__(f"{code} at {field_path}" + (f": {detail}" if detail else ""))


ERROR_CODES = (
    "REJECT_UNKNOWN_INPUT_FIELD",
    "MISSING_REQUIRED_INPUT_FIELD",
    "FORBIDDEN_INPUT_FIELD",
    "INVALID_SYSTEM_ID",
    "INVALID_INPUT_PROVENANCE",
    "INVALID_VISIBILITY_CONTRACT",
    "BLOCKED_MISSING_REQUIRED_SHARED_INPUT",
    "FORBIDDEN_PATH_BEFORE_OPEN",
    "CHARTER_HASH_MISMATCH",
    "HT2_STACK_MANIFEST_MISMATCH",
    "HEURISTIC_ALIAS_FORBIDDEN",
    "UNREGISTERED_GT_DEPENDENCY",
    "SILENT_DEFAULT_FORBIDDEN",
    "SILENT_FIELD_DROP_FORBIDDEN",
)

