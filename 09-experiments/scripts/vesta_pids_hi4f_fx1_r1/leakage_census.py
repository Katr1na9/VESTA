from __future__ import annotations


EXPECTED = {"expected_ht2_status", "expected_relation", "expected_competition", "expected_complete", "correct_answer", "ground_truth_answer", "desired_result", "target_result", "expected_pass"}
CONTAMINATION = {"ground_truth", "attack_label", "known_attack", "evaluator", "u5_record", "cadets_e3_record", "natural_record"}


def census_runtime_surface(value) -> dict:
    expected = contamination = 0
    def walk(node, path="$"):
        nonlocal expected, contamination
        if isinstance(node, dict):
            for key, child in node.items():
                token = str(key).lower()
                if token in EXPECTED:
                    expected += 1
                if token in CONTAMINATION:
                    if path == "$.input_provenance" and child is False:
                        pass
                    else:
                        contamination += 1
                walk(child, f"{path}.{key}")
        elif isinstance(node, list):
            for child in node:
                walk(child, path)
    walk(value)
    return {"expected_result_fields": expected, "contamination_fields": contamination, "status": "PASS" if expected == contamination == 0 else "FAIL"}

