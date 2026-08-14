from __future__ import annotations


def build_identity_lineage(proposal: dict, explicit_alias_map: dict) -> list[dict]:
    identities = {proposal["source_identity"], proposal["terminal_identity"]}
    for step in proposal["ordered_trace_steps"]:
        identities.update((step["source_identity"], step["target_identity"], step["edge_identity"], step["event_identity"]))
    reverse_alias = {target: source for source, target in explicit_alias_map.items()}
    rows = []
    for identity in sorted(identities):
        source = reverse_alias.get(identity, identity)
        rows.append({"source_identity": source, "explicit_alias_resolution": identity if source != identity else None, "track_f_identity": identity, "ht2_facing_identity": identity, "mapping_rule": "EXPLICIT_ALIAS_MAP" if source != identity else "IDENTITY", "mapping_status": "EXACT", "recomputable": True})
    return rows

