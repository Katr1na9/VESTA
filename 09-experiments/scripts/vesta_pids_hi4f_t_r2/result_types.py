from __future__ import annotations


class R2ContractError(RuntimeError):
    def __init__(self, code: str, field_path: str = "$", detail: str = "") -> None:
        self.code = code
        self.field_path = field_path
        self.detail = detail
        super().__init__(f"{code} at {field_path}" + (f": {detail}" if detail else ""))

