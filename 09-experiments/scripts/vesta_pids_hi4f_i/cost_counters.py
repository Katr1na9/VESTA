COUNTER_NAMES = (
    "nodes_considered",
    "edges_considered",
    "events_considered",
    "neighbor_enumerations",
    "cycle_rejections",
    "time_boundary_rejections",
    "host_boundary_rejections",
    "process_boundary_rejections",
    "edge_type_rejections",
    "trace_proposals_emitted",
    "partial_trace_proposals_emitted",
    "raw_slots_emitted",
    "raw_hypotheses_emitted",
    "raw_hypotheses_not_emitted",
    "support_witness_lookups",
    "identity_resolution_operations",
    "ht2_batches_prepared",
)


def empty_cost_counters() -> dict[str, int]:
    return {name: 0 for name in COUNTER_NAMES}


def merge_cost_counters(*rows: dict[str, int]) -> dict[str, int]:
    result = empty_cost_counters()
    for row in rows:
        for name in result:
            result[name] += int(row.get(name, 0))
    return result

