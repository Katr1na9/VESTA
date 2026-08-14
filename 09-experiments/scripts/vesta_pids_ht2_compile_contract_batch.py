from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parents[1]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from vesta_pids_ht2 import compile_contract_batch  # noqa: E402
from vesta_pids_ht2.canonical_json import canonical_bytes, strict_json_loads  # noqa: E402
from vesta_pids_ht2.result_types import HT2ContractError, HT2PathFenceError  # noqa: E402

FORBIDDEN_INPUT_MARKERS = (
    "cadets_e3",
    "ground_truth",
    "ground-truth",
    "orthrus_native",
    "orthrus-native",
    "native_output",
    "u5_natural",
    "sds3_u5",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assert_input_path_allowed(path: Path, *, root: Path = ROOT) -> Path:
    text = str(path).replace("\\", "/").lower()
    if any(marker in text for marker in FORBIDDEN_INPUT_MARKERS):
        raise HT2PathFenceError("FORBIDDEN_INPUT_PATH", "$.input_path", text)
    resolved = path.resolve()
    fixture_root = (root / "09-experiments" / "fixtures").resolve()
    try:
        resolved.relative_to(fixture_root)
    except ValueError as exc:
        raise HT2PathFenceError("INPUT_PATH_NOT_ALLOWLISTED", "$.input_path", str(resolved)) from exc
    return resolved


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def run(input_path: Path, output_dir: Path, ht1_manifest_path: Path) -> dict[str, Any]:
    safe_input = assert_input_path_allowed(input_path)
    manifest = strict_json_loads(ht1_manifest_path.read_text(encoding="utf-8"))
    manifest["_file_sha256"] = sha256_file(ht1_manifest_path)
    batch_input = strict_json_loads(safe_input.read_text(encoding="utf-8"))
    output = compile_contract_batch(batch_input, ht1_semantics_manifest=manifest)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "batch_output.json", output)
    write_json(output_dir / "field_accounting.json", output["field_accounting"])
    write_json(output_dir / "diagnostics.json", output["diagnostics"])
    files = []
    for path in sorted(output_dir.glob("*.json"), key=lambda item: item.name):
        files.append({"path": path.name, "bytes": path.stat().st_size, "sha256": sha256_file(path)})
    manifest_output = {"batch_id": output["batch_id"], "files": files, "canonical_output_sha256": output["canonical_output_sha256"]}
    write_json(output_dir / "batch_manifest.json", manifest_output)
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--ht1-manifest", required=True, type=Path)
    args = parser.parse_args()
    try:
        run(args.input, args.output_dir, args.ht1_manifest)
    except (HT2ContractError, OSError, json.JSONDecodeError) as exc:
        print(f"HT2_FAIL_CLOSED: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
