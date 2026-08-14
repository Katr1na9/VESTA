def excluded_subroutine_operations() -> list[dict]:
    rows = [
        ("D1", "official combined evaluation / evaluation.main", ["tracing.main"], "EXPLICITLY_ABSENT"),
        ("D2", "GT-coupled get_node_predictions / node_evaluation", ["y_true", "precision", "recall", "MCC", "saved result filtering"], "REPLACED_BY_REGISTERED_SHARED_INPUT_BINDING"),
        ("D7", "Ground Truth readers get_ground_truth/get_t2malicious_node", ["GT-derived identities", "malicious node sets"], "EXPLICITLY_ABSENT"),
        ("D8", "GT-colored visualize_dependency_graph", ["GT-colored figure"], "EXPLICITLY_ABSENT"),
        ("D9", "get_GP_of_each_attack", ["per-attack GT set"], "NOT_APPLICABLE"),
    ]
    return [
        {
            "dependency_id": dependency_id,
            "official_subroutine": subroutine,
            "official_output_fields": outputs,
            "track_f_disposition": "EXCLUDE_GT_DEPENDENT_SUBROUTINE",
            "runtime_executed": False,
            "track_f_output_consequence": consequence,
        }
        for dependency_id, subroutine, outputs, consequence in rows
    ]

