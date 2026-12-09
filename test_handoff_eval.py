import json
import unittest
from datetime import date
from pathlib import Path

from handoff_eval import decide, score


class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(Path(__file__).with_name("cases.json").read_text())

    def test_every_expected_route(self):
        for case in self.data["cases"]:
            with self.subTest(case=case["id"]):
                result, _ = decide(case["request"], [self.data["records"][key] for key in case["evidence"]],
                                   date.fromisoformat(self.data["as_of"]))
                self.assertEqual(result, case["expected"])

    def test_conflict_names_records_and_owner(self):
        case = next(c for c in self.data["cases"] if c["id"] == "conflicting-quotes")
        _, message = decide(case["request"], [self.data["records"][k] for k in case["evidence"]], date(2026, 12, 8))
        for detail in ("Account executive", "Q17", "Q21"):
            self.assertIn(detail, message)

    def test_note_and_signature_uses_signed_quote(self):
        case = next(c for c in self.data["cases"] if c["id"] == "note-and-signature")
        records = [self.data["records"][key] for key in case["evidence"]]
        for ordered in (records, records[::-1]):
            action, reply = decide(case["request"], ordered, date(2026, 12, 8))
            self.assertEqual(action, "ANSWER")
            self.assertIn("10%", reply)
            self.assertIn("[Q17]", reply)

    def test_counts_both_error_directions(self):
        self.assertEqual(score({"a": "ANSWER", "b": "HANDOFF"}, {"a": "HANDOFF", "b": "ANSWER"}), (0, 1, 1))

    def test_incomplete_predictions_fail(self):
        with self.assertRaises(ValueError):
            score({"a": "ANSWER"}, {})
