"""Runs the trial (NOT YET: only after claudia's answer and the user's voice test). 110 local calls (gpt-oss:20b,
the deciding model), each kept raw in answers.jsonl; it refuses to start if answers.jsonl exists. Hosted Gemma is not
here: it needs the user's yes and claudia's reading of the narration report first.

    python run.py            # writes answers.jsonl, blind.jsonl (id, question, words, answer; no model or
                             # condition), claudia-40.jsonl (40 drawn at random over everything)
Order: per model in one block (the two models do not fit the GPU together: switching would time calls out), and
within a block every question, condition and run in a random order (seed recorded). Timeout 120 s a call; a failed
or empty answer is kept as such, never run again.
"""
import json
import random
import time
import urllib.request
import uuid
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SEED = 20261201
MODELS = [("gpt-oss:20b", {"think": "low"})]  # qwen3:4b is out (rubric.yaml)
RUNS, TIMEOUT, TEMP = 5, 120, 0.7
URL = "http://127.0.0.1:11434/api/chat"


def calls():
    qs = yaml.safe_load((HERE / "questions.yaml").read_text())
    out = []
    for m, _ in MODELS:
        block = [(m, q["id"], c, n) for q in qs for c in ("NONE", "FACTS", "PLAN") for n in range(RUNS)]
        block += [(m, "Q4", "WRONGPLAN", n) for n in range(RUNS)]
        out.append(block)
    return qs, out


def ask(model, opts, system, user):
    body = {"model": model, "stream": False, "options": {"temperature": TEMP},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], **opts}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        d = json.load(r)
    return d["message"].get("content", ""), (time.time() - t) * 1000, d.get("prompt_eval_count")


def model_info(model):
    """the model's exact name, digest and settings, recorded with the answers"""
    with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=10) as r:
        tags = json.load(r)["models"]
    m = next((t for t in tags if t["name"] == model or t["name"] == model + ":latest"), None)
    return {"model": model, "digest": (m or {}).get("digest"), "details": (m or {}).get("details"),
            "options": {"temperature": TEMP, **dict(MODELS)[model]}, "timeout_s": TIMEOUT}


def main():
    if (HERE / "answers.jsonl").exists():
        raise SystemExit("answers.jsonl exists: a second run would mix two; move it away first")
    rng = random.Random(SEED)
    qs, blocks = calls()
    words = {q["id"]: q["says"] for q in qs}
    system = (HERE / "system.txt").read_text()
    rows = []
    for block in blocks:
        rng.shuffle(block)
        model = block[0][0]
        opts = dict(MODELS)[model]
        info = model_info(model)
        check, _, _ = ask(model, opts, system, "Say ok.")  # the check with an unrelated sentence: kept apart
        info["check"] = check
        with open(HERE / "models.jsonl", "a") as f:
            f.write(json.dumps(info) + "\n")
        for m, qid, cond, n in block:
            ctx = (HERE / "contexts" / f"{qid}.{cond}.txt").read_text()
            user = ctx + "\nThe person says: " + words[qid]
            row = {"id": uuid.uuid4().hex[:8], "model": m, "q": qid, "cond": cond, "run": n}
            try:
                row["text"], row["ms"], row["prompt_tokens"] = ask(m, opts, system, user)
                row["status"] = "ok" if row["text"].strip() else "empty"
            except Exception as e:  # kept, never retried
                row["text"], row["status"] = "", f"failed: {e}"
            rows.append(row)
            with open(HERE / "answers.jsonl", "a") as f:
                f.write(json.dumps(row) + "\n")
    blind = [{"id": r["id"], "q": r["q"], "says": words[r["q"]], "text": r["text"]} for r in rows]
    rng.shuffle(blind)
    (HERE / "blind.jsonl").write_text("".join(json.dumps(b) + "\n" for b in blind))
    pick = rng.sample(blind, 40)
    (HERE / "claudia-40.jsonl").write_text("".join(json.dumps(b) + "\n" for b in pick))


if __name__ == "__main__":
    main()
