from .constants import FORBIDDEN_RUNTIME_KEYS


def validate_runtime_surface(value: object) -> list[str]:
    errors: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower() in FORBIDDEN_RUNTIME_KEYS:
                errors.append(f"forbidden_runtime_key:{key}")
            errors.extend(validate_runtime_surface(child))
    elif isinstance(value, list):
        for child in value:
            errors.extend(validate_runtime_surface(child))
    return errors
