PLACEHOLDERS = {
    "host_identity": "synthetic://vesta/hi4f-fx1/neutral/host/001",
    "process_identity": "synthetic://vesta/hi4f-fx1/neutral/process/001",
    "event_timestamp": 1000,
    "file_token": "synthetic://vesta/hi4f-fx1/neutral/file/001",
    "node_label": "SYNTHETIC_NEUTRAL_NODE",
    "seed_identifier": "synthetic://vesta/hi4f-fx1/neutral/seed/001",
    "run_identifier": "synthetic://vesta/hi4f-fx1/neutral/run/001",
}


def placeholder(category: str):
    if category not in PLACEHOLDERS:
        raise KeyError(f"unregistered placeholder category: {category}")
    return PLACEHOLDERS[category]
