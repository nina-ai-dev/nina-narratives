"""A Gaia2-shaped scenario becomes a desk world and an evaluator's key, checked on an invented scenario (no source)."""
import importlib.util
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("desk_world", HERE / "desk_world.py")
dw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dw)

START = 1741424400  # 2025-03-08 09:00 UTC


def arg(**kw):
    return [{"name": k, "value": v, "value_type": type(v).__name__} for k, v in kw.items()]


def event(eid, kind, app, fn, deps=(), after=0.0, cls="Event", **kw):
    return {"event_id": eid, "class_name": cls, "event_type": kind, "event_relative_time": after, "dependencies": list(deps),
            "action": {"app": app, "function": fn, "args": arg(**kw)}}


def scenario():
    return {
        "metadata": {"definition": {"start_time": START}},
        "apps": [
            {"name": "Calendar", "app_state": {"events": {
                "c2": {"event_id": "c2", "title": "Team lunch", "start_datetime": START + 97200, "end_datetime": START + 100800, "description": None,
                       "location": "Canteen", "attendees": ["Ana Pop"]},
                "c1": {"event_id": "c1", "title": "Dentist", "start_datetime": START + 90000, "end_datetime": START + 93600, "description": "check-up",
                       "location": None, "attendees": []}}}},
            {"name": "Emails", "app_state": {"user_email": "rune@studio.example", "folders": {
                "INBOX": {"emails": [
                    {"email_id": "m2", "parent_id": "m1", "sender": "tomas@studio.example", "recipients": ["rune@studio.example"], "subject": "Re: Quote",
                     "content": "By Friday.", "timestamp": START - 3600, "is_read": False},
                    {"email_id": "m1", "parent_id": None, "sender": "tomas@studio.example", "recipients": ["rune@studio.example"], "subject": "Quote",
                     "content": "Soon.", "timestamp": START - 7200, "is_read": True}]},
                "SENT": {"emails": []}}}},
            {"name": "Chats", "app_state": {"conversations": {}}},
            {"name": "Files", "app_state": {"files": {}}},
            {"name": "AgentUserInterface", "app_state": {"messages": []}},
        ],
        "events": [
            event("u1", "USER", "AgentUserInterface", "send_message_to_agent", content="Move my sync with Ines to tomorrow and tell her."),
            event("o1", "AGENT", "Calendar", "add_calendar_event", ["u1"], cls="OracleEvent", title="Sync with Ines", start_datetime="2025-03-09 11:00:00",
                  end_datetime="2025-03-09 11:30:00"),
            event("o2", "AGENT", "Emails", "send_email", ["o1"], cls="OracleEvent", recipients=["ines@studio.example"], subject="Our sync", content="Tomorrow at 11?"),
            event("o3", "AGENT", "AgentUserInterface", "send_message_to_user", ["o2"], cls="OracleEvent", content="Done."),
            event("e1", "ENV", "Emails", "send_email_to_user_only", ["u1"], 120.0, sender="mara@studio.example", subject="Lunch?", content="Thursday?"),
            event("e2", "ENV", "Emails", "reply_to_email_from_user", ["o3"], 1.0, sender="ines@studio.example", email_id="{{o2}}", content="Eleven is fine."),
            event("e3", "ENV", "Calendar", "delete_calendar_event_by_attendee", ["o3"], 30.0, event_id="{{o1}}", who_delete="Ines Varga"),
            event("e4", "ENV", "Calendar", "add_calendar_event_by_attendee", ["o3"], 30.0, title="Fashion call", start_datetime="2025-03-10 14:00:00",
                  end_datetime="2025-03-10 15:00:00", attendees='["Yuting Liang"]', description="None", location="None", who_add="Yuting Liang"),
            event("e5", "ENV", "Chats", "create_and_add_message", ["o3"], 1.0, conversation_id="x", content="hi"),
            event("e6", "ENV", "Emails", "send_email_to_user_only", ["o2"], 1.0, sender="ines@studio.example", subject="Got it", content="Thanks."),
            event("o4", "AGENT", "Calendar", "delete_calendar_event", ["e4"], cls="OracleEvent", event_id="c1"),
            event("o5", "AGENT", "Calendar", "delete_calendar_event", ["e3"], cls="OracleEvent", event_id="{{o1}}"),
            event("o6", "AGENT", "Chats", "send_message", ["e5"], cls="OracleEvent", user_id="u", content="ok"),
        ],
    }


class World(unittest.TestCase):
    def setUp(self):
        self.world, self.key = dw.desk_world("invented", "adaptability", scenario(), speed=60)

    def test_the_calendar_and_the_mail_are_carried_in_the_desks_form(self):
        w = self.world
        self.assertEqual((w["now"], w["zone"], w["speed"]), ("2025-03-08 09:00", "UTC", 60))
        self.assertEqual([e["summary"] for e in w["calendar"]], ["Dentist", "Team lunch"])  # in the order they begin
        self.assertEqual(w["calendar"][0], {"id": "c1", "summary": "Dentist", "start": "2025-03-09 10:00", "end": "2025-03-09 11:00", "note": "check-up",
                                            "location": "", "guests": []})
        self.assertEqual(w["calendar"][1]["guests"], ["Ana Pop"])
        self.assertEqual([(m["id"], m["thread"], m["unread"]) for m in w["mail"]], [("m1", "m1", False), ("m2", "m1", True)])  # oldest first, a reply in its thread
        json.dumps(w)

    def test_what_the_world_does_is_on_the_desks_clock(self):
        a = self.world["arrivals"]
        self.assertEqual([(x["after"], x["on"]) for x in a], [(120, ""), (1, "answer"), (30, "answer"), (30, "answer")])
        self.assertEqual((a[0]["mail"]["from"], a[0]["mail"]["to"], a[0]["mail"]["subject"]), ("mara@studio.example", "rune@studio.example", "Lunch?"))
        self.assertEqual((a[1]["mail"]["from"], a[1]["mail"]["subject"]), ("ines@studio.example", "Re: Our sync"))  # a reply to what the reference sent
        self.assertEqual(a[2]["gone"], {"summary": "Sync with Ines", "start": "2025-03-09 11:00"})  # an event the reference added: by title and start
        self.assertEqual((a[3]["event"]["summary"], a[3]["event"]["start"], a[3]["event"]["guests"], a[3]["event"]["note"]),
                         ("Fashion call", "2025-03-10 14:00", ["Yuting Liang"], ""))

    def test_what_is_not_carried_is_said(self):  # CONTROL: nothing is dropped silently
        lost = self.key["not_carried"]
        self.assertEqual(lost["apps"], ["Chats", "Files"])
        self.assertEqual(lost["arrivals"], [{"event": "Chats.create_and_add_message", "why": "the desk has no Chats"},
                                            {"event": "Emails.send_email_to_user_only", "why": "follows Emails.send_email, which the desk does not see"}])
        self.assertEqual(self.key["carried"], {"calendar": 2, "mail": 2, "arrivals": 4})

    def test_the_key_names_her_tool_for_each_reference_step(self):
        steps = [(s["gaia2"], s["tool"], "refused" in s) for s in self.key["reference"]]
        self.assertEqual(steps, [
            ("Calendar.add_calendar_event", "google_calendar_add", False),
            ("Emails.send_email", "nina_mail_draft", False),              # a draft: she does not send by herself
            ("AgentUserInterface.send_message_to_user", "answer", False),
            ("Calendar.delete_calendar_event", "google_calendar_remove", True),   # the person's own event: her rule refuses
            ("Calendar.delete_calendar_event", "google_calendar_remove", False),  # the one the reference added: hers to take off
            ("Chats.send_message", None, False)])
        self.assertFalse(self.key["within_her_tools"])
        self.assertEqual((self.key["request"], self.key["request_dates"], self.key["world_starts"]),
                         ("Move my sync with Ines to tomorrow and tell her.", "relative", "2025-03-08 09:00"))

    def test_the_world_holds_nothing_of_the_key(self):  # CONTROL: the reference is the evaluator's alone
        text = json.dumps(self.world)
        for secret in ("Our sync", "Tomorrow at 11?", "Done."):
            self.assertNotIn(secret, text.replace("Re: Our sync", ""))
        self.assertEqual(dw.dates("Book it for October 17"), "named")
        self.assertEqual(dw.dates("Anything new from Tomas?"), "none")


if __name__ == "__main__":
    unittest.main()
