from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
IMPL = ROOT / "09-experiments" / "scripts" / "vesta_pids_hi4f_fx1_r1_materialize_fixtures_impl.py"


def _load_impl():
    spec = importlib.util.spec_from_file_location("fx1_r1_materializer_impl", IMPL)
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load materializer implementation")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build() -> None:
    module = _load_impl()
    original = module.materialize_run

    def materialize_run_with_canonical_replay_label(run_root, contracts, recipes, profiles, a1):
        manifest = original(run_root, contracts, recipes, profiles, a1)
        manifest["run_id"] = "MATERIALIZATION_REPLAY_CANONICAL"
        module.write_canonical(run_root / "bundle_candidate_manifest.json", manifest)
        return manifest

    module.materialize_run = materialize_run_with_canonical_replay_label
    module.build()


def finalize(a1_passed: int, authorized_passed: int) -> None:
    _load_impl().finalize(a1_passed, authorized_passed)

