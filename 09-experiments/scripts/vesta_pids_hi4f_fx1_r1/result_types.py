from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ValidationResult:
    status: str
    diagnostics: tuple[str, ...] = ()
    value: Any = None

