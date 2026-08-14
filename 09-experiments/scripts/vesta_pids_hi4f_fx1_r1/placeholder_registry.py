PLACEHOLDER_CLASSES = (
    "HOST_ID", "PROCESS_ID", "EVENT_ID", "NODE_ID", "FILE_ID",
    "PATH_TOKEN", "TIME_TOKEN", "SEED_ID", "RUN_ID", "SOURCE_ID",
)


def build_registry() -> dict:
    return {
        "registry_id": "VESTA-HI4F-FX1-R1-CANONICAL-SYNTHETIC-PLACEHOLDERS-v1",
        "classes": {name: f"synthetic://vesta/hi4f-fx1-r1/{{fixture}}/{name.lower()}/{{ordinal:02d}}" for name in PLACEHOLDER_CLASSES},
        "fixture_specific_improvisation": False,
        "may_establish_ground_truth_correctness": False,
        "status": "FROZEN",
    }

