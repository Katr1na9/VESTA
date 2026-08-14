import pytest

from vesta_pids_hi4f_fx1_a1.authority_validator import validate_j16_authority, validate_j17_authority
from vesta_pids_hi4f_fx1_a1.downstream_composition_validator import validate_composition
from vesta_pids_hi4f_fx1_a1.mutant_contract_validator import validate_mutant_contract
from vesta_pids_hi4f_fx1_a1_test_support import RESULT, load


@pytest.mark.parametrize("case_id", ["T24", "T25", "T26", "T29", "T30", "T37", "T38", "T39", "T40"])
def test_mutant_and_composition_contracts(case_id):
    mutant = load(RESULT / "fixture_boundary_test_mutant_contract_v1.json")
    if case_id == "T24":
        assert mutant["mutant_must_receive_new_identity"]
    elif case_id == "T25":
        assert "source_sha256" in mutant["required_mutation_lineage"]
    elif case_id == "T26":
        assert mutant["target_stage"] == "HT2_BOUNDARY_PRE_INVOCATION"
    elif case_id == "T29":
        assert load(RESULT / "j16_j17_expected_semantics_preservation_report.json")["J16_HISTORICAL_EXPECTED_SEMANTICS_CHANGED"] is False
    elif case_id == "T30":
        assert load(RESULT / "authority_class_contract.json")["result_conditioned_alternative_action"] is False
    elif case_id == "T37":
        assert validate_j16_authority(load(RESULT / "j16_owner_action_stage_authority_v1.json"))["status"] == "PASS"
    elif case_id == "T38":
        assert validate_j17_authority(load(RESULT / "j17_owner_injection_stage_authority_v1.json"))["status"] == "PASS"
    elif case_id == "T39":
        assert not validate_mutant_contract(mutant)
    elif case_id == "T40":
        assert not validate_composition(load(RESULT / "future_fx1_r_authority_composition_contract.json"))
