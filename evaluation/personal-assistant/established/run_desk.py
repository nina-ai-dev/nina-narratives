"""run_desk.py: Gaia2 scenarios through the whole stack: each scenario's world on nina-live's invented desk, its request
to her task runner, and what became of it kept for score_desk.py.

She must already be running in the harness with the desk (nina-live scripts/harness/office.sh, DESK=fake TYPED=1;
TASKS=local OFFLINE=1 so nothing is spent and nothing leaves). Its env (DIR, PANEL_PORT) is passed through.

    python3 run_desk.py --harness NINA_LIVE --out local/runs/NAME [--ids local/starter.jsonl] [--only ID...]

Per scenario, written to OUT/ID.json: her task's result and calls (her event log), the desk's trace and its state at
the end. A world whose events come after her answer is told she answered, its clock moved past the last of them, and
what she does in the next WAIT seconds is kept too. A scenario already in OUT is not run again.
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DESK = HERE / "local" / "gaia2" / "desk"


def office(harness, *args, wait=None, timeout=1200):
    env = dict(os.environ)
    if wait:
        env["SAY_WAIT"] = str(wait)
    r = subprocess.run([str(Path(harness) / "scripts/harness/office.sh"), *args], capture_output=True, text=True,
                       env=env, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def db():
    return Path(os.environ.get("DIR", str(Path.home() / "nina-harness/office"))) / ".local/share/nina/nina.db"


def last_seq():
    c = sqlite3.connect("file:%s?mode=ro" % db(), uri=True)
    return c.execute("select coalesce(max(seq),0) from events").fetchone()[0]


def task_events(since):
    """Her tasks' events after since: each call (name, args, result, error) and each ending (done, failed, ...)."""
    c = sqlite3.connect("file:%s?mode=ro" % db(), uri=True)
    calls, ends = [], []
    for seq, key, kind, data in c.execute("select seq, key, kind, data from events where stream='task' and seq > ? "
                                          "order by seq", (since,)):
        d = json.loads(data or "{}")
        if kind == "tool":
            calls.append({"task": key, "name": d.get("name"), "args": d.get("args"), "error": d.get("error"),
                          "result": str(d.get("result"))[:600]})
        elif kind in ("done", "failed", "stopped", "limit"):
            ends.append({"task": key, "end": kind, "result": d.get("result") or d.get("error") or "", "calls": d.get("calls"),
                         "turns": d.get("turns")})
    return calls, ends


def desk_json(harness, what):
    rc, out, err = office(harness, "desk", what, timeout=120)
    if rc != 0:
        raise RuntimeError("desk %s: %s" % (what, err.strip()[:300]))
    return json.loads(out)


def run_one(harness, sid, wait_after):
    world = json.loads((DESK / (sid + ".json")).read_text())
    key = json.loads((DESK / (sid + ".key.json")).read_text())
    for _ in range(6):
        rc, out, err = office(harness, "desk", "world", str(DESK / (sid + ".json")), timeout=120)
        if rc == 0:
            break
        time.sleep(5)
    else:
        raise RuntimeError("desk world: " + err.strip()[:300])
    since = last_seq()
    t0 = time.time()
    rc, out, err = office(harness, "task", key["request"], wait=900, timeout=1000)
    took = round(time.time() - t0, 1)
    calls, ends = task_events(since)
    after = {}
    arrivals = world.get("arrivals") or []
    if arrivals:
        office(harness, "desk", "answered", timeout=60)
        mark = last_seq()
        span = max(a.get("after", 0) for a in arrivals) + 60
        office(harness, "desk", "clock", str(int(span)), timeout=60)
        time.sleep(wait_after)
        a_calls, a_ends = task_events(mark)
        after = {"clock_moved": span, "waited": wait_after, "calls": a_calls, "ends": a_ends}
    return {"id": sid, "capability": key["capability"], "request": key["request"], "took_s": took, "task_rc": rc,
            "calls": calls, "ends": ends, "after_answer": after, "trace": desk_json(harness, "trace"),
            "state": desk_json(harness, "state")}


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--harness", required=True, help="the nina-live checkout whose scripts/harness/office.sh runs her")
    p.add_argument("--out", required=True)
    p.add_argument("--ids", default=str(HERE / "local" / "starter.jsonl"))
    p.add_argument("--only", nargs="*")
    p.add_argument("--wait-after", type=int, default=45, help="seconds watched after the world's late events")
    a = p.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ids = a.only or [json.loads(l)["id"] for l in open(a.ids) if l.strip()]
    for i, sid in enumerate(ids, 1):
        f = out / (sid + ".json")
        if f.exists():
            continue
        try:
            r = run_one(a.harness, sid, a.wait_after)
        except Exception as e:   # kept as a run that did not finish: scored as such, never dropped
            r = {"id": sid, "error": "%s: %s" % (type(e).__name__, e)}
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1))
        end = (r.get("ends") or [{}])[-1]
        print("%2d/%d %s %s %ss %s" % (i, len(ids), sid, end.get("end", r.get("error", "no end")), r.get("took_s", "-"),
                                       str(end.get("result", ""))[:100].replace("\n", " ")), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
