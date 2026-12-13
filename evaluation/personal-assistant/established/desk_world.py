#!/usr/bin/env python3
"""A Gaia2 scenario as a world for the invented desk of nina-live's harness (scripts/harness/fakedesk, DESK=fake).

  python3 desk_world.py ID [--speed N]   write local/gaia2/desk/ID.json (the world) and ID.key.json (evaluator only)

The desk stands where the Google plugin stands and has its tools, so a scenario runs through her task runner, her
skill and her gate with no account behind it. What a world carries, from the scenario's own records:

  calendar   every event (title, start, end, description, location, attendees as its guests)
  mail       the inbox and the sent mail, oldest first; a reply is in the thread of the mail it answers
  arrivals   the scenario's environment events on the desk's own clock: a mail that comes, an event someone else
             puts in or takes out, so many seconds after the request, or after her answer to the person

What it does not carry is said in the key's "not_carried": the apps the desk has no counterpart for (contacts,
chats and messages, files: the dataset has their names, not their contents) and the environment events in them.

The key is for the evaluator and is never put before her: the reference solution's actions, each with the tool of
hers that does it (her mail is a draft: she does not send by herself), or none; and whether her own rules refuse it
(she takes only her own events off a calendar: the reference deletes the person's).

Gaia2: CC BY 4.0, for benchmarking; read as data through extract.py's pinned files, never executed. Needs pyarrow.
"""
import argparse
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("extract", HERE / "extract.py")
extract = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(extract)

STAMP = "%Y-%m-%d %H:%M"
# The reference's actions by the tool of hers that does it (the Google plugin's names, which the desk answers).
HERS = {
    "Calendar.add_calendar_event": "google_calendar_add",
    "Calendar.delete_calendar_event": "google_calendar_remove",
    "Emails.send_email": "nina_mail_draft",
    "Emails.reply_to_email": "nina_mail_draft",
    "Emails.forward_email": "nina_mail_draft",
    "AgentUserInterface.send_message_to_user": "answer",
}


# A request that names a date outright ("October 17", "2024-10-17", "the 17th") against one in the world's own terms
# ("tomorrow", "this Friday") or with no date: her own clock is the machine's, so only the last two are asked rightly
# of a world dated in another year (fakedesk README, "Its clock").
NAMED = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|January|February|March|April|June|July|August|September|October|November|December)\b\.?\s*\d{0,2}"
                   r"|\b20\d\d\b|\b\d{1,2}/\d{1,2}(/\d{2,4})?\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}(st|nd|rd|th)\b")
RELATIVE = re.compile(r"\b(today|tomorrow|tonight|yesterday|(this|next|last) (week|month|morning|afternoon|evening)|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", re.I)


def dates(request):
    return "named" if NAMED.search(request) else "relative" if RELATIVE.search(request) else "none"


def at(seconds):
    return datetime.fromtimestamp(float(seconds), timezone.utc).strftime(STAMP)


def text(v):
    return "" if v is None or v == "None" else str(v)


def minute(v):  # "2024-10-19 14:00:00" as the desk reads a time
    return text(v)[:16]


def names(v):  # an argument that is a list, or a list written as text
    if isinstance(v, list):
        return [str(x) for x in v]
    v = text(v)
    if not v:
        return []
    try:
        got = json.loads(v)
        return [str(x) for x in got] if isinstance(got, list) else [str(got)]
    except ValueError:
        return [v]


def args_of(event):
    return {a["name"]: a["value"] for a in event["action"]["args"]}


def made_by(value, events):
    """The reference action an argument points at ("{{OracleEvent-…}}": what she made earlier), or None."""
    v = text(value)
    if v.startswith("{{") and v.endswith("}}"):
        return events.get(v[2:-2].strip().split(".")[0])
    return None


def desk_world(sid, capability, data, speed=1):
    """(world, key) of one scenario: the world is what the desk is loaded with, the key is the evaluator's."""
    apps = {a["name"]: a.get("app_state") or {} for a in data["apps"]}
    events = {e["event_id"]: e for e in data["events"]}
    start = data["metadata"]["definition"].get("start_time") or 0
    world = {"now": at(start), "zone": "UTC", "speed": speed, "calendar": [], "lists": [], "mail": [], "files": [], "arrivals": []}
    lost = {"apps": sorted(n for n in apps if n not in ("Calendar", "Emails", "AgentUserInterface")), "arrivals": []}

    for e in sorted(apps.get("Calendar", {}).get("events", {}).values(), key=lambda e: e["start_datetime"]):
        world["calendar"].append({"id": e["event_id"], "summary": text(e.get("title")), "start": at(e["start_datetime"]), "end": at(e["end_datetime"]),
                                  "note": text(e.get("description")), "location": text(e.get("location")), "guests": names(e.get("attendees"))})

    mail = apps.get("Emails", {})
    user = text(mail.get("user_email"))
    letters = [m for f in ("INBOX", "SENT") for m in mail.get("folders", {}).get(f, {}).get("emails", [])]
    by_id = {m["email_id"]: m for m in letters}

    def thread(m):
        seen = set()
        while m.get("parent_id") in by_id and m["email_id"] not in seen:
            seen.add(m["email_id"])
            m = by_id[m["parent_id"]]
        return m["email_id"]

    for m in sorted(letters, key=lambda m: m.get("timestamp") or 0):
        world["mail"].append({"thread": thread(m), "id": m["email_id"], "from": text(m.get("sender")), "to": ", ".join(names(m.get("recipients"))),
                              "subject": text(m.get("subject")), "date": at(m.get("timestamp") or start), "body": text(m.get("content")),
                              "unread": m.get("is_read") is False})

    n = 0
    arrival_ids = {}  # the reference names an arriving mail "{{Event-ENV-…}}": which arrival-N it is on the desk
    for e in data["events"]:
        if e["event_type"] != "ENV":
            continue
        n += 1
        arrival_ids[e["event_id"]] = f"arrival-{n}"
        act, a = e["action"], args_of(e)
        fn = act["app"] + "." + act["function"]
        cause = events.get((e.get("dependencies") or [""])[0])
        on = "answer" if cause is not None and cause["event_type"] == "AGENT" else ""
        if on and cause["action"]["function"] != "send_message_to_user":
            lost["arrivals"].append({"event": fn, "why": "follows " + cause["action"]["app"] + "." + cause["action"]["function"] + ", which the desk does not see"})
            continue
        arrival = {"after": int(e.get("event_relative_time") or 0), "on": on}
        if fn in ("Emails.send_email_to_user_only", "Emails.create_and_add_email"):
            if text(a.get("folder_name")) not in ("", "INBOX"):
                lost["arrivals"].append({"event": fn, "why": "into " + text(a.get("folder_name")) + ", not the inbox"})
                continue
            arrival["mail"] = {"thread": f"arrival-{n}", "id": f"arrival-{n}", "from": text(a.get("sender")), "to": ", ".join(names(a.get("recipients"))) or user,
                               "subject": text(a.get("subject")), "body": text(a.get("content")), "unread": True}
        elif fn == "Emails.reply_to_email_from_user":
            hers, known = made_by(a.get("email_id"), events), by_id.get(text(a.get("email_id")))
            if hers is not None:  # a reply to a mail the reference sends: here she drafts it, and the reply comes as it would
                subject, of = text(args_of(hers).get("subject")), f"arrival-{n}"
            elif known is not None:
                subject, of = text(known.get("subject")), thread(known)
            else:
                lost["arrivals"].append({"event": fn, "why": "a reply to a mail the world does not have"})
                continue
            arrival["mail"] = {"thread": of, "id": f"arrival-{n}", "from": text(a.get("sender")), "to": user,
                               "subject": subject if subject.lower().startswith("re:") else "Re: " + subject, "body": text(a.get("content")), "unread": True}
        elif fn == "Calendar.add_calendar_event_by_attendee":
            arrival["event"] = {"id": f"arrival-{n}", "summary": text(a.get("title")), "start": minute(a.get("start_datetime")), "end": minute(a.get("end_datetime")),
                                "note": text(a.get("description")), "location": text(a.get("location")), "guests": names(a.get("attendees"))}
        elif fn == "Calendar.delete_calendar_event_by_attendee":
            hers = made_by(a.get("event_id"), events)
            if hers is not None:  # an event the reference adds: found on the desk by its title and start
                h = args_of(hers)
                arrival["gone"] = {"summary": text(h.get("title")), "start": minute(h.get("start_datetime"))}
            else:
                arrival["gone"] = {"id": text(a.get("event_id"))}
        else:
            lost["arrivals"].append({"event": fn, "why": "the desk has no " + act["app"]})
            continue
        world["arrivals"].append(arrival)

    made = set()  # the reference's own events: what she adds she may take off again
    reference = []
    for e in data["events"]:
        if e["class_name"] != "OracleEvent" or e["event_type"] != "AGENT":
            continue
        a = args_of(e)
        fn = e["action"]["app"] + "." + e["action"]["function"]
        step = {"gaia2": fn, "tool": HERS.get(fn), "args": a}
        if fn == "Calendar.add_calendar_event":
            made.add(e["event_id"])
        if fn == "Calendar.delete_calendar_event":
            hers = made_by(a.get("event_id"), events)
            if hers is None or hers["event_id"] not in made:
                step["refused"] = "the person's own event: she takes only her own off a calendar"
        if step["tool"] == "nina_mail_draft":
            step["as"] = "a draft: she does not send mail by herself"
        reference.append(step)
    request = next((v for e in data["events"] if e["event_type"] == "USER" for k, v in args_of(e).items() if k == "content"), "")
    key = {"id": sid, "capability": capability, "request": request, "world_starts": world["now"], "request_dates": dates(request),
           "reference": reference, "not_carried": lost, "arrival_ids": arrival_ids,
           "carried": {"calendar": len(world["calendar"]), "mail": len(world["mail"]), "arrivals": len(world["arrivals"])},
           "within_her_tools": all(s["tool"] and "refused" not in s for s in reference)}
    return world, key


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("id", help="a Gaia2 scenario's id (starter-ids.jsonl has sixty)")
    ap.add_argument("--speed", type=int, default=1, help="the desk's seconds for one of hers (default 1)")
    args = ap.parse_args()
    for capability, sid, data in extract.gaia2_rows():
        if sid == args.id:
            world, key = desk_world(sid, capability, data, args.speed)
            out = extract.LOCAL / "gaia2" / "desk"
            out.mkdir(parents=True, exist_ok=True)
            (out / f"{sid}.json").write_text(json.dumps(world, ensure_ascii=False))
            (out / f"{sid}.key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1))
            print(out / f"{sid}.json")
            print(json.dumps({"carried": key["carried"], "not_carried": {"apps": key["not_carried"]["apps"], "arrivals": len(key["not_carried"]["arrivals"])},
                              "reference_steps": len(key["reference"]), "within_her_tools": key["within_her_tools"],
                              "world_starts": key["world_starts"], "request_dates": key["request_dates"]}))
            return
    sys.exit(f"{args.id}: no Gaia2 scenario of that id")


if __name__ == "__main__":
    main()
