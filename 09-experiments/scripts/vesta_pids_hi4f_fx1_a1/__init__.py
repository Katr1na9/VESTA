"""Validation API for the FX1-A1 Owner authority freeze."""

from .authority_validator import validate_j16_authority, validate_j17_authority

__all__ = ["validate_j16_authority", "validate_j17_authority"]
