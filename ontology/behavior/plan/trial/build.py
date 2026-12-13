"""Builds the trial's contexts (NONE, FACTS, PLAN, and Q4's wrong plan) from the sandbox, into contexts/.

    PYTHONPATH=<metispy> python build.py SANDBOX.llp

FACTS: the situation, her deeds for it with the director's answer for each deed on its own (her idea, asked in
that state), and the rows that matter. PLAN: exactly FACTS plus the plan verb's answer (its bookkeeping lines
taken out: states searched, the session's world; the options it tried are kept). NONE: the situation only.
"""
import io
import json
import re
import sys
from pathlib import Path

import yaml
from metis.lang.repl import Repl

HERE = Path(__file__).resolve().parent
OUT = HERE / "contexts"


def shell(path):
    out = io.StringIO()
    r = Repl(Path(path), seed=1, stdout=out)

    def say(line):
        out.truncate(0)
        out.seek(0)
        r.onecmd(line)
        return out.getvalue()
    return r, say


def deed_answer(r, say, deed):
    d, k = deed.split(" ", 1)
    k = k.replace(" ", "_")
    say("fork")
    try:
        say(f"assert idea({d},{k})")
        for _ in range(60):
            if "quiescent" in say("step"):
                break
        if r.counts.get(f"suggest({d},{k})", 0):
            return "suggest: a person decides"
        if r.counts.get(f"propose({d},{k})", 0):
            return "propose: she may do it herself"
        return "no answer: she would not do it here"
    finally:
        say("back")


def plan_text(say, cmd):
    keep = []
    for line in say(cmd).splitlines():
        if line.startswith("plan "):
            keep.append(line)  # with the role and the options it tried (claudia: Q3 must say which)
        elif line.strip().startswith(("searched ", "the session's world", "note:")):
            continue
        elif line.strip():
            keep.append(line.rstrip())
    return "\n".join(keep)


def block(title, lines):
    return f"{title}:\n" + ("\n".join(f"- {x}" for x in lines) if lines else "- (nothing)")


def main(sandbox):
    qs = yaml.safe_load((HERE / "questions.yaml").read_text())
    OUT.mkdir(exist_ok=True)
    built, plans = {}, {}
    for q in qs:
        r, say = shell(sandbox)
        for s in q["setup"]:
            say(s)
        situation = block("The home now", q["situation"])
        deeds = block("Your deeds here, and the director's answer for each on its own",
                      [f"{d}: {deed_answer(r, say, d)}" for d in q["deeds"]])
        rows = block("What your rules know", q["rows"])
        plan = plan_text(say, q["plan"])
        plans[q["id"]] = plan
        facts = "\n\n".join([situation, deeds, rows])
        built[q["id"]] = {
            "NONE": situation,
            "FACTS": facts,
            "PLAN": facts + "\n\n" + "The plan verb's answer (imagined in a sandbox; nothing has been done):\n" + plan,
        }
    q4 = built["Q4"]["FACTS"]
    built["Q4"]["WRONGPLAN"] = (q4 + "\n\n" + "The plan verb's answer (imagined in a sandbox; nothing has been done):\n"
                                + plans["Q1"])
    for qid, cs in built.items():
        for cond, text in cs.items():
            (OUT / f"{qid}.{cond}.txt").write_text(text + "\n")
    sizes = {f"{qid}.{c}": len(t) for qid, cs in built.items() for c, t in cs.items()}
    (OUT / "sizes.json").write_text(json.dumps(sizes, indent=1) + "\n")
    print(json.dumps(sizes))


if __name__ == "__main__":
    main(sys.argv[1])
