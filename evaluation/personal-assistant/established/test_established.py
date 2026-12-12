"""The tracked starter is well formed and is the selection the extractor's rule gives, checked without the sources."""
import hashlib
import importlib.util
import json
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("extract", HERE / "extract.py")
extract = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extract)


class Starter(unittest.TestCase):
    def setUp(self):
        self.rows = [json.loads(line) for line in (HERE / "starter-ids.jsonl").read_text().splitlines() if line.strip()]

    def test_twelve_of_each_capability_no_id_twice(self):
        self.assertEqual(Counter(r["capability"] for r in self.rows), {c: extract.STARTER_PER_CAPABILITY for c in extract.GAIA2})
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        self.assertTrue(all(r["source"] == "gaia2" and r["support"] in ("answer", "has", "draft", "lacks") for r in self.rows))

    def test_each_capability_is_in_the_order_of_its_ids_hashes(self):
        for capability in extract.GAIA2:
            ids = [r["id"] for r in self.rows if r["capability"] == capability]
            self.assertEqual(ids, sorted(ids, key=lambda i: hashlib.sha256(i.encode()).hexdigest()), capability)

    def test_it_holds_ids_only(self):  # the sources stay with their publishers: no request, no reference action
        self.assertTrue(all(set(r) == {"source", "id", "capability", "support"} for r in self.rows))


class Rule(unittest.TestCase):
    def test_support(self):
        self.assertEqual(extract.support([]), "answer")
        self.assertEqual(extract.support(["Calendar.add_calendar_event", "Chats.send_message"]), "has")
        self.assertEqual(extract.support(["Calendar.add_calendar_event", "Emails.reply_to_email"]), "draft")
        self.assertEqual(extract.support(["Emails.send_email", "Calendar.delete_calendar_event"]), "lacks")

    def test_scope_and_starter(self):
        def scenario(sid, app, fn):
            return {"metadata": {"definition": {"start_time": 0}}, "apps": [{"name": app}], "events": [
                {"class_name": "Event", "event_type": "USER", "action": {"app": "AgentUserInterface", "function": "send_message_to_agent", "args": [{"name": "content", "value": "do it"}]}},
                {"class_name": "OracleEvent", "event_type": "AGENT", "event_relative_time": 1.0, "action": {"app": app, "function": fn, "args": [{"name": "x", "value": "1"}]}}]}
        inside, brief, key = extract.gaia2_entry("time", "a", scenario("a", "Calendar", "add_calendar_event"))
        outside, _, _ = extract.gaia2_entry("time", "b", scenario("b", "Shopping", "checkout"))  # CONTROL: another skill's field
        self.assertTrue(inside["in_scope"] and inside["support"] == "has")
        self.assertFalse(outside["in_scope"])
        self.assertEqual(brief["request"], "do it")
        self.assertNotIn("reference", brief)  # what she is given holds nothing of the key
        self.assertEqual(key["reference"][0]["function"], "add_calendar_event")
        self.assertEqual([s["id"] for s in extract.starter([inside, outside])], ["a"])


if __name__ == "__main__":
    unittest.main()
