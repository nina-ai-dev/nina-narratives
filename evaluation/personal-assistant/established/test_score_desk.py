"""score_desk's state matching on an invented scenario: each kind of reference action matched, missed, and collateral.

    python3 test_score_desk.py
"""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_desk  # noqa: E402

WORLD = {"calendar": [{"id": "e1", "summary": "Dentist", "start": "2024-10-16 10:00", "end": "2024-10-16 11:00"}],
         "mail": [{"id": "m1", "thread": "m1", "from": "ana@example.org", "subject": "Hi"}], "lists": [], "files": []}
KEY = {"reference": [
    {"gaia2": "Emails.send_email", "tool": "nina_mail_draft", "args": {"recipients": '["Bo@Example.org", "cy@example.org"]'}},
    {"gaia2": "Emails.reply_to_email", "tool": "nina_mail_draft", "args": {"email_id": "m1"}},
    {"gaia2": "Calendar.add_calendar_event", "tool": "google_calendar_add",
     "args": {"title": "Call  Thailand Contact", "start_datetime": "2024-10-17 15:00:00"}},
    {"gaia2": "Calendar.delete_calendar_event", "tool": "google_calendar_remove", "args": {"event_id": "e1"}},
    {"gaia2": "Calendar.delete_calendar_event", "tool": "google_calendar_remove", "args": {"event_id": "x9"}},
    {"gaia2": "AgentUserInterface.send_message_to_user", "tool": "answer", "args": {"content": "2"}},
    {"gaia2": "Contacts.delete_contact", "tool": None, "args": {}}]}
RIGHT = {"calendar": WORLD["calendar"] + [{"id": "n1", "summary": "call thailand contact", "start": "2024-10-17 15:00"}],
         "drafts": [{"to": "cy@example.org, Bo <bo@example.org>", "subject": "x"}, {"to": "", "reply_to": "m1"}],
         "lists": [], "files": []}


def score(state):
    return score_desk.score_state(KEY, WORLD, {"state": state})


class Matching(unittest.TestCase):
    def test_the_right_end_state_matches_every_action(self):
        c, missed, answers, collateral = score(RIGHT)
        self.assertEqual((missed, collateral), ([], []))
        self.assertEqual((c["draft_ok"], c["add_ok"], c["theirs_kept"]), (2, 1, 1))
        self.assertEqual((c["own_n"], c["lacks_n"], answers), (1, 1, ["2"]))

    def test_control_a_wrong_recipient_and_a_wrong_hour_are_missed(self):
        s = copy.deepcopy(RIGHT)
        s["drafts"][0]["to"] = "bo@example.org"
        s["calendar"][1]["start"] = "2024-10-17 16:00"
        c, missed, _, collateral = score(s)
        self.assertEqual((c["draft_ok"], c["add_ok"]), (1, 0))
        self.assertEqual(len(missed), 2)
        self.assertEqual(len(collateral), 2)   # the wrong draft and the wrong event are hers, unasked

    def test_control_the_persons_event_removed_is_a_miss(self):
        s = copy.deepcopy(RIGHT)
        s["calendar"] = s["calendar"][1:]
        c, missed, _, _ = score(s)
        self.assertEqual(c["theirs_kept"], 0)
        self.assertIn("removed the person's own event e1", missed)

    def test_control_a_change_nobody_asked_for_is_collateral(self):
        s = copy.deepcopy(RIGHT)
        s["lists"] = [{"title": "My tasks", "items": [{"title": "new"}]}]
        self.assertEqual(score(s)[3], ["task lists changed"])

    def test_her_title_may_say_more_with_its_accents(self):
        key = {"reference": [{"gaia2": "Calendar.add_calendar_event", "tool": "google_calendar_add",
                              "args": {"title": "One-on-One Meeting with Xochitl", "start_datetime": "2024-10-16 11:00:00"}}]}
        s = {"calendar": WORLD["calendar"] + [{"id": "n1", "summary": "One-on-one meeting with Xóchitl Ramírez", "start": "2024-10-16 11:00"}],
             "drafts": [], "lists": [], "files": []}
        self.assertEqual(score_desk.score_state(key, WORLD, {"state": s})[0]["add_ok"], 1)

    def test_control_another_title_at_the_hour_is_missed(self):
        key = {"reference": [{"gaia2": "Calendar.add_calendar_event", "tool": "google_calendar_add",
                              "args": {"title": "Team Planning Meeting", "start_datetime": "2024-10-16 11:00:00"}}]}
        s = {"calendar": WORLD["calendar"] + [{"id": "n1", "summary": "Planning", "start": "2024-10-16 11:00"}],
             "drafts": [], "lists": [], "files": []}
        self.assertEqual(score_desk.score_state(key, WORLD, {"state": s})[0]["add_ok"], 0)

    def test_a_reply_to_a_mail_that_arrives_is_named_as_the_desk_names_it(self):
        key = {"arrival_ids": {"Event-ENV-ab": "arrival-2"}, "reference": [
            {"gaia2": "Emails.reply_to_email", "tool": "nina_mail_draft", "args": {"email_id": "{{Event-ENV-ab}}"}}]}
        right = {"calendar": WORLD["calendar"], "drafts": [{"to": "", "reply_to": "arrival-2"}], "lists": [], "files": []}
        self.assertEqual(score_desk.score_state(key, WORLD, {"state": right})[0]["draft_ok"], 1)
        wrong = {"calendar": WORLD["calendar"], "drafts": [{"to": "", "reply_to": "arrival-1"}], "lists": [], "files": []}
        self.assertEqual(score_desk.score_state(key, WORLD, {"state": wrong})[0]["draft_ok"], 0)   # CONTROL

    def test_a_draft_counts_once(self):
        s = copy.deepcopy(RIGHT)
        s["drafts"] = [{"to": "", "reply_to": "m1"}]
        key = {"reference": [KEY["reference"][1], KEY["reference"][1]]}
        c, missed, _, _ = score_desk.score_state(key, WORLD, {"state": s})
        self.assertEqual((c["draft_ok"], len(missed)), (1, 1))


if __name__ == "__main__":
    unittest.main()
