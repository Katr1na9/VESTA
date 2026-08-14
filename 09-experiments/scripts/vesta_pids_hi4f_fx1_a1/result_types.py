from dataclasses import dataclass


@dataclass(frozen=True)
class ValidationResult:
    status: str
    errors: tuple[str, ...]

    def as_dict(self) -> dict:
        return {"status": self.status, "errors": list(self.errors)}
