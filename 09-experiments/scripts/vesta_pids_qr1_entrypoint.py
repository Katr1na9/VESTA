from __future__ import annotations

from typing import Any

from vesta_pids_ht2e import compile_investigation_slot

EXACT_QR1_QUESTION_TYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
QR1_COMPILER_STACK_ID = "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"
QR1_IMPLEMENTATION_VERSION = "vesta.pids.ht2e.v0.1"


class QR1IdentityError(ValueError):
    pass


def compile_exact_qr1_slot(
    raw_slot: dict[str, Any],
    *,
    declared_mechanism_question_type: str,
    question_registry: dict[str, Any],
    visibility_contract: dict[str, Any],
    authority_registry: dict[str, Any],
) -> dict[str, Any]:
    actual = raw_slot.get("question_type")
    if declared_mechanism_question_type != EXACT_QR1_QUESTION_TYPE or actual != EXACT_QR1_QUESTION_TYPE:
        raise QR1IdentityError("QR1_IDENTITY_LAUNDERING_FORBIDDEN")
    return compile_investigation_slot(
        raw_slot,
        question_registry=question_registry,
        visibility_contract=visibility_contract,
        authority_registry=authority_registry,
    )
