def deferred_evaluator_operations() -> list[dict]:
    locations = {
        "D3": ("src/attack_reconstruction/tracing_methods/depimpact.py:95-181", "labelling.get_ground_truth", ["TP/FP detailed CSV", "GT-colored visualization"]),
        "D5": ("src/attack_reconstruction/tracing.py:12-75", "transfer_results_of_node_evaluation/get_new_stats", ["post-reconstruction metrics", "logs"]),
        "D6": ("src/detection/evaluation.py:13-50", "standard_evaluation", ["plots", "false-positive-in-malicious-window ratio"]),
    }
    return [
        {
            "dependency_id": dependency_id,
            "official_source_location": source,
            "official_operation_id": operation,
            "official_output_fields": outputs,
            "track_f_disposition": "EVALUATOR_ONLY_RELOCATION",
            "execution_status": "DEFERRED_NOT_EXECUTED",
            "earliest_allowed_stage": "F8_AFTER_F7_SEAL",
            "reconstruction_output_influence": "NONE_IN_TRACK_F",
            "backflow_allowed": False,
        }
        for dependency_id, (source, operation, outputs) in locations.items()
    ]

