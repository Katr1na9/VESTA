from __future__ import annotations

import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "vesta_pids_mb1r_runtime.py"
SPEC = importlib.util.spec_from_file_location("mb1r_runtime", SCRIPT)
assert SPEC and SPEC.loader
M = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(M)


def test_projection_schema_excludes_gt() -> None:
    source = SCRIPT.read_text(encoding="utf-8")
    assert 'rows.append({"node_id": str(node_id), "score_hex": score.hex(), "y_hat": y_hat})' in source
    assert 'value["y_true"]' not in source
    assert 'value["tw_with_max_loss"]' not in source


def test_native_wrapper_bypasses_gt_reading_entrypoints() -> None:
    source = SCRIPT.read_text(encoding="utf-8")
    assert "DEPIMPACT(graph, poi, scores" in source
    assert "depimpact.main(" not in source
    assert "tracing.main(" not in source
    assert "get_ground_truth" not in source


def test_binding_load_occurs_after_mechanism_selection() -> None:
    source = SCRIPT.read_text(encoding="utf-8")
    n = source[source.index("def arm_n("):source.index("def arm_v(")]
    v = source[source.index("def arm_v("):source.index("def main(")]
    assert n.index("mapping = load_binding") > n.index("DEPIMPACT(")
    assert v.index("mapping = load_binding") > v.index("chosen =")


def test_vesta_uses_mu1_graphs_and_not_raw_archives() -> None:
    source = SCRIPT.read_text(encoding="utf-8")
    v = source[source.index("def arm_v("):source.index("def main(")]
    assert "torch.load(path" in v
    assert "tarfile" not in v
    assert "historical_to1_scores_reused" in v
