import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from vesta_e3c2_independent_evaluator.core import evaluate_archive, packed


def record(kind, value):
    return {"datum": {f"com.bbn.tc.schema.avro.cdm18.{kind}": value}}


def event(uuid, source, destination, ts=10, event_type="EVENT_WRITE"):
    return record("Event", {"uuid": uuid, "subject": source, "predicateObject": destination,
                            "timestampNanos": ts, "type": event_type})


class IndependentEvaluatorTests(unittest.TestCase):
    def make_archive(self, lines):
        root = tempfile.TemporaryDirectory()
        path = Path(root.name) / "fixture.tar.gz"
        with tarfile.open(path, "w:gz") as tar:
            for name in ("a", "b", "c"):
                payload = b"".join(json.dumps(row).encode() + b"\n" for row in lines.get(name, []))
                info = tarfile.TarInfo(name); info.size = len(payload)
                tar.addfile(info, io.BytesIO(payload))
        return root, path

    def test_direct_and_ordered_two_hop(self):
        root, path = self.make_archive({"a": [event("ANCHOR","S","T"), event("D2","S","T",11),
                                              event("E1","S","M",12), event("E2","M","T",13)]})
        try:
            units = [{"unit_id":"U","definition":{"seed_entity_uuid":"S","terminal_entity_uuid":"T",
                      "anchor_event_uuid":"ANCHOR","alternative_family":["ALT_OTHER_DIRECT_EVENT","ALT_VIA_ONE_INTERMEDIATE"]}}]
            result = evaluate_archive(path, units, ["a","b","c"], 0, 20, expected_sha256=None)
            labels = {(x["unit_id"], x["alternative_id"]): x["label"] for x in result["cells"]}
            self.assertEqual("SAT", labels[("U","ALT_OTHER_DIRECT_EVENT")])
            self.assertEqual("SAT", labels[("U","ALT_VIA_ONE_INTERMEDIATE")])
        finally: root.cleanup()

    def test_clean_exhaustion_is_unsat_and_missing_member_invalid(self):
        root, path = self.make_archive({"a": [event("ANCHOR","S","T")]})
        units = [{"unit_id":"U","definition":{"seed_entity_uuid":"S","terminal_entity_uuid":"T",
                  "anchor_event_uuid":"ANCHOR","alternative_family":["ALT_OTHER_DIRECT_EVENT","ALT_VIA_ONE_INTERMEDIATE"]}}]
        try:
            clean = evaluate_archive(path, units, ["a","b","c"], 0, 20, expected_sha256=None)
            self.assertTrue(all(x["label"] == "UNSAT" for x in clean["cells"]))
            invalid = evaluate_archive(path, units, ["a","b","missing"], 0, 20, expected_sha256=None)
            self.assertTrue(all(x["label"] == "INVALID" for x in invalid["cells"]))
        finally: root.cleanup()

    def test_time_order_and_mediator_constraints(self):
        root, path = self.make_archive({"a": [event("ANCHOR","S","T"), event("LATE","S","M",15),
                                              event("EARLY","M","T",14), event("SELF1","S","S",11),
                                              event("SELF2","S","T",12)]})
        units = [{"unit_id":"U","definition":{"seed_entity_uuid":"S","terminal_entity_uuid":"T",
                  "anchor_event_uuid":"ANCHOR","alternative_family":["ALT_VIA_ONE_INTERMEDIATE"]}}]
        try:
            result = evaluate_archive(path, units, ["a","b","c"], 0, 20, expected_sha256=None)
            self.assertEqual("UNSAT", result["cells"][0]["label"])
        finally: root.cleanup()

    def test_canonical_json_is_deterministic(self):
        self.assertEqual(packed({"b":1,"a":2}), packed({"a":2,"b":1}))


if __name__ == "__main__": unittest.main()
