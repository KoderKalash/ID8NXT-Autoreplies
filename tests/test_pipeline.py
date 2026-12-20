import json
from pathlib import Path
import tempfile
import unittest
from support_inbox.pipeline import process, run


DATA = Path("data/client-inbox.json")


def payload():
    return json.loads(DATA.read_text(encoding="utf-8"))


def by_id(rows, email_id):
    return next(row for row in rows if row["email_id"] == email_id)


class PipelineTests(unittest.TestCase):
    def test_sensitive_safety_report_never_auto_reply(self):
        row = by_id(process(payload()), "m11")
        self.assertEqual(row["routing_decision"], "ESCALATE_TO_HUMAN")
        self.assertIn("unplugged", row["suggested_response"].lower())

    def test_unverified_refund_has_no_promise_and_is_escalated(self):
        row = by_id(process(payload()), "m02")
        self.assertEqual(row["routing_decision"], "ESCALATE_TO_HUMAN")
        self.assertIsNone(row["matched_ticket_id"])
        self.assertNotIn("will receive", row["suggested_response"].lower())

    def test_unmatched_ticket_does_not_fabricate_context(self):
        row = by_id(process(payload()), "m21")
        self.assertIsNone(row["matched_ticket_id"])
        self.assertIsNone(row["relevant_ticket_context"])

    def test_every_input_has_one_output_and_exports(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            rows = run(DATA, Path(temp_dir))
            self.assertEqual(len(rows), 24)
            self.assertEqual(len({row["email_id"] for row in rows}), 24)
            self.assertTrue((Path(temp_dir) / "processed_inbox.json").exists())
            self.assertTrue((Path(temp_dir) / "processed_inbox.csv").exists())

    def test_malformed_message_is_preserved_safely(self):
        rows = process({"inbox": [None], "open_tickets_export": {"tickets": []}})
        self.assertEqual(rows[0]["email_id"], "invalid-1")
        self.assertEqual(rows[0]["processing_status"], "processed")
