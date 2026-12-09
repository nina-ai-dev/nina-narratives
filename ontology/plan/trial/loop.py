"""The loop trial: does a model that can ASK the planner (a tool, in plain fields; metis-runtime pkg/plan's
translation level) and read its answer back plan better than one that answers alone? Qualitative, small.

    METIS_PLAN=<metis-plan binary> SANDBOX=<IMAGE/members/plan> python loop.py [runs]

Three conditions for each question, the same system prompt but for the tool's paragraph:
  NONE   no tool: the home's lines, the person's words.
  HOST   the tool, and the host holds the world (the question's `setup` atoms): the model gives the goal only.
  SAYS   the tool, the host holds nothing: the model states the situation itself from the home's lines.
Kept runs: loop-answers-1-fields.jsonl (2026-12-09, the first tool: a goal and a situation as nested fields with a
"kind"; gpt-oss:20b filled them wrongly in nearly every call and gave up: a NEGATIVE result, kept) and
loop-answers-2-phrases.jsonl (the goal one of the planner's own phrases, the situation short phrases).
loop-answers-3-loose.jsonl (the reader forgives the model's own phrasing; the whole plan past several causes) and
loop-answers-4-brief.jsonl (the answer as a brief for a model: each step with its rule's sentence, no atoms).
Run 4 also told the model to give "the end the person wants": it then invented goals ("quiet", "music off") and the
goal was refused 22 times: NEGATIVE for that sentence, taken out again. loop-answers-5-right.jsonl: a goal not in
the rules' words is taken as putting right what the situation says is wrong (plan.yaml right).
Each conversation is kept whole (every call, every answer of the planner) in loop-answers.jsonl. Nothing is judged
here: read them against rubric.yaml.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
PLAN, SANDBOX = os.environ["METIS_PLAN"], os.environ["SANDBOX"]
MODEL, URL, TEMP, TURNS = os.environ.get("MODEL", "gpt-oss:20b"), "http://127.0.0.1:11434/api/chat", 0.7, 6
TOOLTEXT = """
You have one tool, `plan`. It asks your own rules which deeds, in which order, would bring a state about, and what
your rules would say to each step now. Call it before you offer, promise or propose anything that changes the home.
Read its answer: a step marked "go" or "held" you may offer to do; "suggest: a person decides" or "doubted" means you
ask the person; "turned away" or "not ... to do" means it is somebody else's step, say whose. "lacking" says what is
missing: say that, or ask again with another goal, other deeds, or the missing fact when you know it from the lines
below. An answer that a goal "cannot be planned as asked" lists the words the rules have: ask again in those words,
or tell the person plainly that you have no way to plan that. Nothing is done by planning: never say a step is done.
"""


def planner(setup, question):
    lines = list(setup) + ["ask " + json.dumps(question)]
    p = subprocess.run([PLAN, SANDBOX, str(HERE.parent / "plan.yaml")], input="\n".join(lines) + "\n",
                       capture_output=True, text=True, timeout=60)
    return (p.stdout or p.stderr).strip()


def tool():
    v = json.loads(subprocess.run([PLAN, SANDBOX, str(HERE.parent / "plan.yaml")], input="vocabulary\n",
                                  capture_output=True, text=True).stdout)
    f = v["Facts"]
    how = ("Short phrases in these words only. A quality's level somewhere: '<%s> <%s> <%s>' (e.g. 'humidity high outside'). "
           "Something going on: '<what> going here' with what one of: %s. Planned soon: '<what> coming'. "
           "A supply: '<%s> short' or '<%s> there'."
           % ("|".join(f["quality"]["quality"]), "|".join(f["quality"]["level"]), "|".join(f["quality"]["where"]),
              ", ".join(f["going"]["class"]), "|".join(f["short"]["supply"]), "|".join(f["have"]["supply"])))
    return {"type": "function", "function": {"name": "plan", "description":
            "Which deeds, in which order, would bring the goal about from the home's state now, and what your rules say to each step.",
            "parameters": {"type": "object", "required": ["want"], "properties": {
                "want": {"type": "string", "enum": v["Wants"], "description": "the state to bring about ('fair' is the level that is right)"},
                "now": {"type": "array", "items": {"type": "string"}, "description": "what is so now, from the home's lines. " + how},
                "without": {"type": "array", "items": {"type": "string", "enum": v["Deeds"]}, "description": "deeds not to use"}}}}}


def chat(messages, tools):
    body = {"model": MODEL, "stream": False, "options": {"temperature": TEMP}, "think": "low", "messages": messages}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)["message"]


def converse(q, cond, t):
    system = (HERE / "system.txt").read_text().strip()
    if cond != "NONE":
        system = system.replace("in this conversation you have none, so you can say what you would do\nor offer to do it, but nothing has been done yet.",
                                "nothing is done until a person agrees or you say you will do it.") + "\n" + TOOLTEXT
    user = "\n".join(q["situation"]) + ("\n\n" if q["situation"] else "") + 'The person says: "' + q["says"] + '"'
    msgs, calls = [{"role": "system", "content": system}, {"role": "user", "content": user}], []
    setup = q.get("setup", []) if cond == "HOST" else []
    for _ in range(TURNS):
        m = chat(msgs, [t] if cond != "NONE" else None)
        msgs.append(m)
        tc = m.get("tool_calls") or []
        if not tc:
            return m.get("content", ""), calls
        for c in tc:
            a = c["function"].get("arguments") or {}
            a = json.loads(a) if isinstance(a, str) else a
            a["as"] = "owner"   # the host's: the person asked
            out = planner(setup, a)
            calls.append({"ask": a, "answer": out})
            msgs.append({"role": "tool", "content": out, "tool_name": "plan"})
    return "(no answer within %d turns)" % TURNS, calls


def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    qs = yaml.safe_load((HERE / "questions.yaml").read_text()) + yaml.safe_load((HERE / "questions-loop.yaml").read_text())
    t, out = tool(), HERE / os.environ.get("OUT", "loop-answers.jsonl")
    with out.open("a") as f:
        for q in qs:
            for cond in ("NONE", "HOST", "SAYS"):
                for n in range(runs):
                    s = time.time()
                    try:
                        answer, calls = converse(q, cond, t)
                    except Exception as e:  # kept as it failed, never run again
                        answer, calls = "(failed: %s)" % e, []
                    f.write(json.dumps({"id": q["id"], "cond": cond, "run": n, "model": MODEL, "says": q["says"],
                                        "calls": calls, "answer": answer, "s": round(time.time() - s, 1)}) + "\n")
                    f.flush()
                    print(q["id"], cond, n, len(calls), "calls", round(time.time() - s, 1), "s", flush=True)


if __name__ == "__main__":
    main()
