from __future__ import annotations


def namespace_for(fixture_id: str) -> str:
    return f"synthetic://vesta/hi4f-fx1-r1/{fixture_id[:3]}/"


def synthetic_id(fixture_id: str, role: str, index: int = 1) -> str:
    return f"{namespace_for(fixture_id)}{role.lower()}/{index:02d}"

