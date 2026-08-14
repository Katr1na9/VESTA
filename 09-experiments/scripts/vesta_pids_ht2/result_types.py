from __future__ import annotations


class HT2ContractError(ValueError):
    def __init__(self, diagnostic_code: str, field_path: str, message: str = "") -> None:
        super().__init__(message or diagnostic_code)
        self.diagnostic_code = diagnostic_code
        self.field_path = field_path


class HT2PathFenceError(HT2ContractError):
    pass
