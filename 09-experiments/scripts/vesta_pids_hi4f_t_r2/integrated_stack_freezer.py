from __future__ import annotations

from .canonical_json import canonical_sha256
from .constants import A1_AUTHORITY_BUNDLE_SHA256, C1_STACK_SHA256, FIXTURE_BUNDLE_MANIFEST_SHA256, HT2_STACK_SHA256, TRACK_F_STACK_SHA256


def freeze_integrated_stack(bindings: dict) -> dict:
    manifest = {
        "INTEGRATED_STACK_ID": "VESTA-TRACK-F-C1-HT2-INTEGRATED-SYNTHETIC-STACK-v1",
        "track_f_stack_manifest_sha256": TRACK_F_STACK_SHA256,
        "c1_stack_manifest_sha256": C1_STACK_SHA256,
        "ht2_stack_manifest_sha256": HT2_STACK_SHA256,
        "fixture_bundle_manifest_sha256": FIXTURE_BUNDLE_MANIFEST_SHA256,
        "a1_authority_bundle_manifest_sha256": A1_AUTHORITY_BUNDLE_SHA256,
        **bindings,
        "status": "FROZEN",
    }
    manifest["manifest_sha256"] = canonical_sha256(manifest)
    return manifest

