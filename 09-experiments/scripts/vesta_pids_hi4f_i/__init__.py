"""VESTA Track F GT-blind synthetic/contract core.

This package is an independently identified comparator and is not official
ORTHRUS. It never imports ORTHRUS, PIDSMaker, or the HT2 runtime.
"""

from .core_pipeline import run_track_f_core
from .focal_trigger import instantiate_focal_triggers
from .ht2_batch_preparer import prepare_ht2_batch_input
from .raw_hypothesis_emitter import emit_raw_hypotheses
from .selected_subgraph import build_selected_subgraph
from .slot_emitter import emit_raw_slots
from .trace_proposer import propose_dependency_traces
from .visibility_validator import validate_track_f_input

__all__ = [
    "validate_track_f_input",
    "instantiate_focal_triggers",
    "emit_raw_slots",
    "propose_dependency_traces",
    "build_selected_subgraph",
    "emit_raw_hypotheses",
    "prepare_ht2_batch_input",
    "run_track_f_core",
]
