#!/usr/bin/env python3
"""A SITL run, turn by turn: what was said, her tools, the house's service calls, gate rows, tasks, narration."""
import json, sqlite3, sys
from pathlib import Path

run = Path(sys.argv[1])
db = sqlite3.connect(f"file:{run/'nina.db'}?mode=ro", uri=True)
ev = db.execute("select at, stream, kind, key, data from events order by seq").fetchall()
turns = [(at, json.loads(d)["text"]) for at, st, k, key, d in ev if st == "dialog" and k == "turn"]
narr = [json.loads(l) for l in open(run / "narration.jsonl")] if (run / "narration.jsonl").exists() else []
ha = []
for l in open(run / "trace.jsonl"):
    try:
        d = json.loads(l)
    except Exception:
        continue
    c = d.get("ha_call")
    if c and c.get("domain") not in ("calendar", "todo", "weather"):   # the house's actions, not the agenda's reads
        ha.append({"at": c.get("at"), "call": f"{c.get('domain')}.{c.get('service')} {json.dumps(c.get('data'))[:120]}"})
bounds = [t for t, _ in turns] + [1e12]
t0 = turns[0][0] if turns else 0
for i, (at, text) in enumerate(turns):
    end = bounds[i + 1]
    print(f"\n=== turn {i+1} (+{at-t0:.0f}s): {text}")
    for a, st, k, key, d in ev:
        if not (at <= a < end):
            continue
        try:
            d = json.loads(d)
        except Exception:
            continue
        if st == "dialog" and k == "tool":
            r = d.get("result") or {}
            print(f"   tool {d.get('name')} {json.dumps(d.get('args'))[:140]} -> {r.get('status')}: {str(r.get('text'))[:160]}")
        elif st == "dialog" and k == "reply_done":
            print(f"   SAID: {d.get('said','')[:300]}")
        elif st == "dialog" and k == "no_reply":
            print(f"   NO REPLY after {d.get('waited_s')}s")
        elif st in ("gate", "dialoguegate") or k in ("verdict", "gate", "held", "refused_by_gate"):
            print(f"   GATE {st}/{k}: {json.dumps(d)[:220]}")
        elif st == "task" and k in ("created", "done", "failed", "tool", "steer"):
            print(f"   TASK {k}: {json.dumps(d)[:220]}")
        elif st == "reasoning" and k in ("result", "refused", "doubt"):
            print(f"   RULE {d.get('domain', key)}: {d.get('rule','')} {d.get('status','')} {str(d.get('text') or d.get('line') or '')[:120]}")
    for d in ha:
        a = d.get("at") or d.get("t") or 0
        if at <= a < end:
            print(f"   HA {json.dumps(d)[:200]}")
    for n in narr:
        if at <= n.get("at", 0) < end:
            print(f"   NARRATION ({n.get('kind')}, {n.get('lag_s',0):.1f}s): {n.get('text','')[:260]}")
streams = {}
for a, st, k, key, d in ev:
    streams.setdefault(st, set()).add(k)
print("\nstreams:", {s: sorted(k)[:12] for s, k in streams.items() if s not in ("world",)})
