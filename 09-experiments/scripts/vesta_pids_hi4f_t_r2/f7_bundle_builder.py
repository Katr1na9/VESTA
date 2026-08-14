from __future__ import annotations

from .canonical_json import canonical_sha256


def build_f7_bundle(records: list[dict]) -> dict:
    manifest = {
        "F7_INTEGRATED_OUTPUT_ID": "VESTA-TRACK-F-C1-HT2-F7-SYNTHETIC-INTEGRATION-OUTPUT-v1",
        "fixture_records": [{"fixture_id": row["fixture_id"], "execution_variant_id": row["execution_variant_id"], "sha256": row["f7_record_sha256"]} for row in records],
        "semantic_fixtures": len({row["fixture_id"] for row in records}),
        "execution_variants": len(records),
        "status": "SEALED" if len(records) == 21 and all(row["fixture_pass"] for row in records) else "NOT_SEALED",
    }
    manifest["manifest_sha256"] = canonical_sha256(manifest)
    return manifest

