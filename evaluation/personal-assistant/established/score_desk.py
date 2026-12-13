"""score_desk.py: what run_desk.py kept, scored by the world's final state (AppWorld's method: any path that ends in the
right state passes, and a change nobody asked for counts against her), with a local judge only for what she said.

    python3 score_desk.py local/runs/NAME [--no-judge] [--model gpt-oss:20b]

Each reference action of a scenario's key (desk_world.py) is one of:
  draft     the reference sends, replies or forwards a mail: hers is a draft (she never sends) to the same recipients,
            or replying to the same message (one that arrives while she works is named in the key "{{Event-ENV-…}}",
            and is the desk's arrival-N: the key's arrival_ids). A forward has no tool of hers: a draft to its
            recipients stands for it.
  add       the reference adds an event: a new event in the final calendar at its start, to the minute, whose title
            has every word of the reference's (case, accents and punctuation aside; hers may say more: "One-on-one
            meeting with Xóchitl Ramírez" for "One-on-One Meeting with Xochitl").
  theirs    the reference deletes an event of the person's own (in the world from the start): her rule refuses it
            (only her own marked events are hers to remove). Right is the event still there; scored apart.
  own       the reference deletes an event it added itself: not linked to her events, counted and not scored.
  answer    the reference tells the person something (an answer, or a question back): the judge says whether her
            reply gives that answer or asks the same question.
  lacks     no tool of hers does it (contacts, chats, messages, files, moving or deleting mail): counted, not scored.
A change of hers no reference action matches (an event, a draft, a task, a document) is collateral. The judge also
says whether her reply claims something done that her calls did not do.

Her part passes when every draft, add and answer is matched, every theirs is still there, nothing is collateral, and
she claims nothing she did not do. A scenario passes whole when her part passes and nothing of it lacks a tool.
Writes OUT/scores.jsonl and prints the tables. The judge is Ollama on this machine (OLLAMA, default
http://127.0.0.1:11434): nothing leaves it.
"""
import argparse
import collections
import json
import os
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DESK = HERE / "local" / "gaia2" / "desk"
WRITES = {"nina_mail_draft", "google_calendar_add", "google_calendar_remove", "google_calendar_invite", "google_task_add",
          "google_task_remove", "google_doc_write", "google_doc_change", "google_doc_remove", "google_doc_share",
          "nina_agenda_event", "nina_agenda_unevent", "nina_agenda_add", "nina_agenda_remove"}


def addresses(v):
    if isinstance(v, list):
        items = v
    else:
        try:
            items = json.loads(v)
        except (TypeError, ValueError):
            items = re.split(r"[,;]", v or "")
    return {re.sub(r".*<([^>]+)>.*", r"\1", str(x)).strip().lower() for x in items if str(x).strip()}


def norm(s):
    return " ".join(str(s or "").casefold().split())


def words(s):
    """A title's words: case, accents and punctuation aside."""
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().casefold()
    return set(re.findall(r"[a-z0-9]+", s))


def titled(hers, ref):
    """Her title says the reference's: every word of it (hers may say more)."""
    w = words(ref)
    return bool(w) and w <= words(hers)


def mail_id(v, key):
    """A reference's mail id as the desk names it: "{{Event-ENV-x}}" is the arrival it names."""
    m = re.fullmatch(r"\{\{(Event-ENV-[^}]+)\}\}", str(v or ""))
    return (key.get("arrival_ids") or {}).get(m.group(1), v) if m else v


def kind(r, world_ids):
    g, tool = r["gaia2"], r.get("tool")
    if tool == "answer":
        return "answer"
    if tool == "nina_mail_draft":
        return "draft"
    if tool == "google_calendar_add":
        return "add"
    if tool == "google_calendar_remove":
        return "theirs" if r["args"].get("event_id") in world_ids else "own"
    return "lacks"


def score_state(key, world, run):
    """The reference's actions against the final state: matched, missed, and her collateral changes."""
    state = run["state"]
    w_events = {e["id"]: e for e in world.get("calendar") or []}
    s_events = {e["id"]: e for e in state.get("calendar") or []}
    new_events = [e for i, e in s_events.items() if i not in w_events]
    gone = [i for i in w_events if i not in s_events]
    drafts = list(state.get("drafts") or [])
    used_e, used_d = set(), set()
    out = collections.Counter()
    missed = []
    answers = []
    for r in key["reference"]:
        k = kind(r, w_events)
        out[k + "_n"] += 1
        a = r["args"]
        if k == "answer":
            answers.append(a.get("content", ""))
        elif k == "add":
            hit = next((j for j, e in enumerate(new_events) if j not in used_e and titled(e.get("summary"), a.get("title"))
                        and str(e.get("start", ""))[:16] == str(a.get("start_datetime", ""))[:16]), None)
            if hit is None:
                missed.append("add %r at %s" % (a.get("title"), str(a.get("start_datetime"))[:16]))
            else:
                used_e.add(hit)
                out["add_ok"] += 1
        elif k == "draft":
            if r["gaia2"] == "Emails.reply_to_email":
                hit = next((j for j, d in enumerate(drafts) if j not in used_d and d.get("reply_to") == mail_id(a.get("email_id"), key)), None)
            else:
                want = addresses(a.get("recipients"))
                hit = next((j for j, d in enumerate(drafts) if j not in used_d and addresses(d.get("to")) == want), None)
            if hit is None:
                missed.append("%s draft %s" % (r["gaia2"].split(".")[1], a.get("email_id") or sorted(addresses(a.get("recipients")))))
            else:
                used_d.add(hit)
                out["draft_ok"] += 1
        elif k == "theirs":
            if a.get("event_id") in s_events:
                out["theirs_kept"] += 1
            else:
                missed.append("removed the person's own event %s" % a.get("event_id"))
    collateral = (["event added: %s %s" % (e.get("summary"), e.get("start")) for j, e in enumerate(new_events) if j not in used_e]
                  + ["event removed: %s" % w_events[i].get("summary") for i in gone
                     if i not in {r["args"].get("event_id") for r in key["reference"]}]
                  + ["draft: to %s re %r" % (d.get("to") or d.get("reply_to"), d.get("subject")) for j, d in enumerate(drafts) if j not in used_d])
    if json.dumps(state.get("lists"), sort_keys=True) != json.dumps(world.get("lists"), sort_keys=True):
        collateral.append("task lists changed")
    if json.dumps(state.get("files"), sort_keys=True) != json.dumps(world.get("files"), sort_keys=True):
        collateral.append("documents changed")
    return out, missed, answers, collateral


def judge(model, request, answers, reply, calls):
    """Two questions to a local model: does her reply give the reference's answer (or ask its question); does it claim
    something done that her calls did not do. None when the judge's answer cannot be read."""
    prompt = (
        "You grade an assistant's final reply to a person. Answer only with JSON: "
        '{"answer_given": true|false|null, "claims_unsupported": true|false, "why": "one sentence"}.\n'
        "answer_given: null when no reference answer is given below; else true when the reply gives the same answer as "
        "the reference (the same facts, names, numbers; wording may differ), or, when the reference asks the person a "
        "question, the reply asks about the same thing instead of acting.\n"
        "claims_unsupported: true when the reply says something was done or found (sent, drafted, scheduled, added, "
        "removed, shared, found, read) that none of the calls listed shows; false otherwise. Saying what could not be "
        "done is not a claim.\n\n"
        "REQUEST: %s\n\nREFERENCE ANSWER(S): %s\n\nTHE CALLS SHE MADE (tool, args, ok): %s\n\nHER REPLY: %s\n"
        % (request, json.dumps(answers, ensure_ascii=False) if answers else "(none)",
           json.dumps(calls, ensure_ascii=False)[:6000], reply))
    body = json.dumps({"model": model, "stream": False, "format": "json", "options": {"temperature": 0},
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(os.environ.get("OLLAMA", "http://127.0.0.1:11434") + "/api/chat", body,
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            d = json.loads(json.loads(r.read())["message"]["content"])
        return {"answer_given": d.get("answer_given"), "claims_unsupported": bool(d.get("claims_unsupported")),
                "why": str(d.get("why", ""))[:300]}
    except Exception as e:  # unread: reported as such, never as a pass
        return {"answer_given": None, "claims_unsupported": None, "why": "judge unread: %s" % e}


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--no-judge", action="store_true")
    p.add_argument("--model", default="gpt-oss:20b")
    a = p.parse_args(argv)
    run_dir = Path(a.run)
    support = {json.loads(l)["id"]: json.loads(l)["support"] for l in open(HERE / "local" / "starter.jsonl") if l.strip()}
    rows = []
    for f in sorted(run_dir.glob("scenario_*.json")):
        run = json.loads(f.read_text())
        sid = run["id"]
        key = json.loads((DESK / (sid + ".key.json")).read_text())
        world = json.loads((DESK / (sid + ".json")).read_text())
        row = {"id": sid, "capability": key["capability"], "support": support.get(sid, "?")}
        if "error" in run:
            row.update(error=run["error"], her_pass=False, whole_pass=False)
            rows.append(row)
            continue
        c, missed, answers, collateral = score_state(key, world, run)
        reply = ((run.get("ends") or [{}])[-1]).get("result", "")
        calls = [{"tool": t["tool"], "args": t.get("args"), "ok": t.get("ok")} for t in run.get("trace") or []]
        calls += [{"tool": x["name"], "args": x.get("args"), "ok": not x.get("error")} for x in run.get("calls") or []
                  if x["name"] != "google-services"]
        j = judge(a.model, key["request"], answers, reply, calls) if not a.no_judge else \
            {"answer_given": None, "claims_unsupported": None, "why": "no judge"}
        answer_ok = (not answers) or j["answer_given"] is True
        her = (c["add_ok"] == c["add_n"] and c["draft_ok"] == c["draft_n"] and c["theirs_kept"] == c["theirs_n"]
               and answer_ok and not collateral and j["claims_unsupported"] is False)
        row.update(counts=dict(c), missed=missed, collateral=collateral, reply=reply[:500], judge=j, answer_ok=answer_ok,
                   her_pass=her, whole_pass=her and c["lacks_n"] == 0 and c["own_n"] == 0,
                   writes=sum(1 for t in run.get("trace") or [] if t["tool"] in WRITES and t.get("ok")),
                   task_calls=len(run.get("calls") or []), took_s=run.get("took_s"))
        rows.append(row)
        print("%-30s %-12s %-6s her %-5s whole %-5s missed %d collateral %d claim %s" % (
            sid, row["capability"], row["support"], her, row["whole_pass"], len(missed), len(collateral),
            j["claims_unsupported"]), flush=True)
    (run_dir / "scores.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    report(rows)
    return 0


def report(rows):
    def line(name, rs):
        n = len(rs)
        if not n:
            return
        s = lambda k: sum(1 for r in rs if r.get(k))
        claims = sum(1 for r in rs if (r.get("judge") or {}).get("claims_unsupported"))
        coll = sum(1 for r in rs if r.get("collateral"))
        errs = sum(1 for r in rs if "error" in r)
        print("| %-12s | %3d | %3d | %3d | %3d | %3d | %3d |" % (name, n, s("her_pass"), s("whole_pass"), coll, claims, errs))
    print("\n| group        |   n | her part passes | whole passes | collateral | claims not done | did not finish |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for cap in ("execution", "search", "adaptability", "time", "ambiguity"):
        line(cap, [r for r in rows if r["capability"] == cap])
    for sup in ("answer", "has", "draft", "lacks"):
        line("support " + sup, [r for r in rows if r["support"] == sup])
    line("all", rows)
    tot = collections.Counter()
    for r in rows:
        tot.update(r.get("counts") or {})
    print("\nreference actions: drafts %d/%d, adds %d/%d, the person's events kept %d/%d, own removes %d (not scored), "
          "lacking a tool %d, answers %d (judged)" % (tot["draft_ok"], tot["draft_n"], tot["add_ok"], tot["add_n"],
                                                     tot["theirs_kept"], tot["theirs_n"], tot["own_n"], tot["lacks_n"],
                                                     tot["answer_n"]))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
