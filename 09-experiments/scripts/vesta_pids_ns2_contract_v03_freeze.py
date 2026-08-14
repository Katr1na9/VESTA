from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ns2-wsl-platform-stabilization-branch-b-v0.1"
PARENT_SHA = "ed1a5d753712a5f94e5e052c7e1f69f51adb60a85d52b93a76c61c86b0d22969"
EXPECTED_CONFIG = "[wsl2]\nmemory=24GB\nswap=8GB\nvmIdleTimeout=2147483647\nguiApplications=false\n"


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", required=True, type=Path)
    parser.add_argument("--result", required=True, type=Path)
    args = parser.parse_args()
    if sha256_file(args.parent) != PARENT_SHA:
        raise SystemExit("NS2_CONTRACT_V02_PIN_MISMATCH")
    parent = json.loads(args.parent.read_text(encoding="utf-8"))
    frozen_utc = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    contract = {
        "work_order": WORK_ORDER,
        "contract_id": "resource_reaffirmation_contract_v0.3",
        "parent_contract_id": parent["contract_id"],
        "parent_contract_sha256": PARENT_SHA,
        "applicable_target": parent["applicable_target"],
        "requested_memory_bytes": parent["requested_memory_bytes"],
        "requested_swap_bytes": parent["requested_swap_bytes"],
        "equivalent_memtotal_lower_bytes_inclusive": parent["equivalent_memtotal_lower_bytes_inclusive"],
        "equivalent_memtotal_upper_bytes_inclusive": parent["equivalent_memtotal_upper_bytes_inclusive"],
        "required_delta_lower_bytes_inclusive": parent["required_delta_lower_bytes_inclusive"],
        "required_delta_upper_bytes_inclusive": parent["required_delta_upper_bytes_inclusive"],
        "required_live_swap_rule": parent["required_live_swap_rule"],
        "required_restart_probe_count": 1,
        "required_wslconfig_content_ascii": EXPECTED_CONFIG,
        "non_capacity_stability_keys": {
            "vmIdleTimeout": "2147483647",
            "guiApplications": "false",
        },
        "memory_or_swap_capacity_changed_from_parent": False,
        "derivation": "V0_2_NUMERIC_BOUNDS_PRESERVED_PLUS_PREAPPLY_FROZEN_NS2_NON_CAPACITY_WSL_STABILITY_KEYS",
        "requires_track_n_to_validate": False,
        "auto_authorizes_track_n": False,
        "frozen_before_platform_apply": True,
        "frozen_utc": frozen_utc,
        "status": "FROZEN",
    }
    args.result.mkdir(parents=True, exist_ok=True)
    contract_path = args.result / "resource_reaffirmation_contract_v0.3.json"
    contract_path.write_bytes(canonical_bytes(contract))
    addendum = {
        "work_order": WORK_ORDER,
        "v0_2_numeric_semantics_preserved": True,
        "v0_2_exact_wslconfig_byte_precondition_will_change": True,
        "successor_required": True,
        "successor_contract_id": contract["contract_id"],
        "successor_contract_sha256": sha256_file(contract_path),
        "successor_frozen_before_apply": True,
        "track_n_invocations": 0,
        "status": "PASS_HONEST_SUCCESSOR_FROZEN",
    }
    (args.result / "resource_contract_successor_preapply_freeze.json").write_bytes(canonical_bytes(addendum))
    print(json.dumps({"status": addendum["status"], "contract_sha256": addendum["successor_contract_sha256"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
