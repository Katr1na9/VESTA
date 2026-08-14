from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from vesta_pids_hi4f_i import run_track_f_core
from vesta_pids_hi4f_i.canonical_json import canonical_bytes
from vesta_pids_hi4f_i.path_fence import validate_input_path
from vesta_pids_hi4f_i.error_codes import ContractError
from vesta_pids_hi4f_i_test_support import synthetic_input
from test_vesta_pids_hi4f_i_hypothesis_emission import charter_bundle


def test_t08_t10_forbidden_paths_rejected_before_open():
    for path in ["datasets/CADETS_E3/data.json", "Ground_Truth/labels.csv", "U5/records.jsonl", "09-experiments/external/ORTHRUS/data/input.json"]:
        with pytest.raises(ContractError):
            validate_input_path(path, allowed_roots=["09-experiments/fixtures/VESTA_PIDS_HI4F_I_CORE_IMPLEMENTATION_v0.1"])


def test_t06_t07_runtime_packages_are_not_imported():
    assert importlib.util.find_spec("vesta_pids_hi4f_i") is not None
    assert not any(name.startswith("vesta_pids_ht2") for name in sys.modules)
    assert not any(name.startswith("orthrus") or name.startswith("pidsmaker") for name in sys.modules)


def test_t29_no_success_conditioned_retraversal_field_exists():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    assert "retravel" not in json.dumps(out).lower()


def test_t47_dual_replay_is_byte_exact():
    a = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    b = run_track_f_core(copy.deepcopy(synthetic_input()), charter_bundle=copy.deepcopy(charter_bundle()))
    assert canonical_bytes(a) == canonical_bytes(b)


def test_i24_container_permutation_is_byte_exact():
    value = synthetic_input()
    permuted = {key: value[key] for key in reversed(list(value))}
    permuted["evidence_graph"]["nodes"] = list(reversed(permuted["evidence_graph"]["nodes"]))
    permuted["evidence_graph"]["edges"] = list(reversed(permuted["evidence_graph"]["edges"]))
    a = run_track_f_core(value, charter_bundle=charter_bundle())
    b = run_track_f_core(permuted, charter_bundle=charter_bundle())
    assert canonical_bytes(a) == canonical_bytes(b)


def test_t41_t45_scope_ceiling_is_explicit():
    out = run_track_f_core(synthetic_input(), charter_bundle=charter_bundle())
    assert out["authorization_fence"] == {"natural_audit_authorized": False, "ha1_authorized": False, "hm1_authorized": False, "hb_authorized": False, "authority_authorized": False, "u6_authorized": False}
    assert out["natural_effect_claimed"] is False
