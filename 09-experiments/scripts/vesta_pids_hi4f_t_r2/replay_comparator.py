from __future__ import annotations

from .canonical_json import canonical_sha256


def _scientific(value: dict) -> dict:
    return {"status": value.get("status"), "canonical_fixture_results": value.get("canonical_fixture_results", value.get("fixture_results", []))}


def compare_runs(run_a: dict, run_b: dict) -> dict:
    a = canonical_sha256(_scientific(run_a))
    b = canonical_sha256(_scientific(run_b))
    return {"status": "BYTE_EXACT_MATCH" if a == b else "MISMATCH", "run_a_scientific_sha256": a, "run_b_scientific_sha256": b}

