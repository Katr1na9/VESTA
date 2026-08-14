from dataclasses import dataclass


@dataclass(frozen=True)
class StageResult:
    stage: str
    status: str


@dataclass(frozen=True)
class Diagnostic:
    object_identity: str
    severity: str
    error_code: str
    field_path: str

