"""VESTA-PIDS OP2 deterministic Track O evidence-index materializer."""

from .materializer import (
    OP2ContractError,
    REQUIRED_EVIDENCE_INDEX_FIELDS,
    materialize_evidence_index,
    validate_gt_bindings,
)

__all__ = [
    "OP2ContractError",
    "REQUIRED_EVIDENCE_INDEX_FIELDS",
    "materialize_evidence_index",
    "validate_gt_bindings",
]
