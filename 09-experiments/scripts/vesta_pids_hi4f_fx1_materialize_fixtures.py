from __future__ import annotations

import json

from vesta_pids_hi4f_fx1.field_authority import fx1_critical_ambiguities
from vesta_pids_hi4f_fx1.fixture_materializer import materialize_fixture_bundle


def main() -> int:
    ambiguities = fx1_critical_ambiguities()
    result = materialize_fixture_bundle([{}] * 19, materialization_contract_bundle={"field_authority_registry": {"rows": ambiguities}})
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return 0 if result["status"] == "BLOCKED_AMBIGUOUS_NO_PARTIAL_FREEZE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
