#!/usr/bin/env python3
"""Extract the published personal-assistant benchmarks this suite builds on, into local/ (never committed).

  python3 extract.py            download the pinned files (about 810 MB), verify them, write local/
  python3 extract.py --check    the same, and fail if the starter it selects is not starter-ids.jsonl
  python3 extract.py --world ID write one Gaia2 scenario's world to local/gaia2/worlds/ID.json

Sources, each pinned to a revision and verified by SHA-256:

  Gaia2      huggingface.co/datasets/meta-agents-research-environments/gaia2  (CC BY 4.0; 800 scenarios)
  MyPCBench  github.com/ljang0/MyPCBench                                      (MIT; 184 tasks with rubrics)

Needs Python 3 with pyarrow (the Gaia2 files are Parquet). Nothing of the sources is executed: they are read as
data. The repository tracks this extractor and the selected ids only; the sources stay with their publishers.
"""
import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"

GAIA2_REV = "78ea3bdbdeec2bdcd6afa5420915d8a22f23ed99"
GAIA2_URL = "https://huggingface.co/datasets/meta-agents-research-environments/gaia2/resolve/" + GAIA2_REV + "/{0}/validation-00000-of-00001.parquet"
GAIA2 = {  # capability: sha256 of its Parquet file
    "execution": "d6ded47be84b740866ca7617e45d4409f7ecf36f9b94b7beb3f1af6da99d0198",
    "search": "a8f2d1a0085a29b1e5de446d42187b0293d309c5e2b6722510c7ce005e625a14",
    "adaptability": "e449bf40b5dbb26df844c23c62e8ea94ee313ea6dd13d4aedb730fd8c1a6230e",
    "time": "4642061f6f5e67e3853cec9bf7879eac19e073306131245af84da9a0cf817e16",
    "ambiguity": "e4cd018c58708f2e8b4d08ec868a837e98efd4aafa7afee6b864685ba41f5feb",
}
MYPC_REV = "937ec49882508223c7ea3f79ead3330c6810feb1"
MYPC_URL = "https://raw.githubusercontent.com/ljang0/MyPCBench/" + MYPC_REV + "/tasks/final/{0}"
MYPC = {
    "all_tasks_with_grading.json": "3b6ecf7ab91d7f572a320aca0f6dd11ee01fbd47b1ccfe141bd6a88bf53cf54c",
    "task_types.json": "1307fdbb06a7b932246bd66f84258a3aa92c643c1e037694117e85aad55a66a4",
}

# Her field: what a personal assistant's own services hold. A Gaia2 scenario is in scope when every action of its
# reference solution is in one of these apps (AgentUserInterface is the answer to the person). Shopping, cabs and
# flat hunting are other skills' fields.
IN_SCOPE = {"Emails", "Calendar", "Contacts", "Messages", "Chats", "Files", "AgentUserInterface"}
# What the reference does, against her tools at the catalogue's pins (VERIFICATION.md): she has it; she has it as a
# draft (she does not send mail by herself); the rest she has no tool for.
HAS = {"Calendar.add_calendar_event", "Messages.send_message", "Chats.send_message",
       "Messages.send_message_to_group_conversation", "Chats.send_message_to_group_conversation"}
DRAFT = {"Emails.send_email", "Emails.reply_to_email", "Emails.forward_email"}
STARTER_PER_CAPABILITY = 12
# MyPCBench apps with a counterpart among her services (mail, calendar, chat, files, the work suite).
MYPC_CORE = {"HooliMail", "HooliCalendar", "HooliChat", "Files", "HooliWork"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(url, path, want):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        print("fetching", url, file=sys.stderr)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "extract.py"}), timeout=600) as r, open(path, "wb") as f:
            for block in iter(lambda: r.read(1 << 20), b""):
                f.write(block)
    got = sha256(path)
    if got != want:
        sys.exit(f"{path.name}: sha256 {got}, pinned {want}: the source changed or the download is damaged")
    return path


def support(writes):
    w = set(writes)
    if not w:
        return "answer"
    if w <= HAS:
        return "has"
    if w <= HAS | DRAFT:
        return "draft"
    return "lacks"


def rank(key):
    return hashlib.sha256(key.encode()).hexdigest()


def gaia2_rows():
    import pyarrow.parquet as pq
    for capability, digest in GAIA2.items():
        path = fetch(GAIA2_URL.format(capability), LOCAL / "source" / "gaia2" / f"{capability}.parquet", digest)
        for row in pq.read_table(path, columns=["scenario_id", "data"]).to_pylist():
            yield capability, row["scenario_id"], json.loads(row["data"])


def gaia2_entry(capability, sid, data):
    events = data["events"]
    oracle = [e for e in events if e["class_name"] == "OracleEvent" and e["event_type"] == "AGENT"]
    acts = [(e["action"]["app"], e["action"]["function"], {a["name"]: a["value"] for a in e["action"]["args"]}, e.get("event_relative_time")) for e in oracle]
    request = next((a["value"] for e in events if e["event_type"] == "USER" for a in e["action"]["args"] if a["name"] == "content"), "")
    writes = [f"{app}.{fn}" for app, fn, _, _ in acts if app != "AgentUserInterface"]
    env = [e for e in events if e["event_type"] == "ENV"]
    entry = {"id": sid, "capability": capability, "in_scope": {app for app, _, _, _ in acts} <= IN_SCOPE,
             "support": support(writes), "timed_events": len(env), "reference_steps": len(acts)}
    brief = {"id": sid, "capability": capability, "request": request, "start_time": data["metadata"]["definition"].get("start_time"),
             "apps": [a.get("name") for a in data["apps"]]}
    key = {"id": sid, "reference": [{"app": app, "function": fn, "args": args, "after": after} for app, fn, args, after in acts],
           "environment": [{"app": e["action"]["app"], "function": e["action"]["function"], "at": e.get("event_relative_time"),
                            "args": {a["name"]: a["value"] for a in e["action"]["args"]}} for e in env]}
    return entry, brief, key


def starter(index):
    out = []
    for capability in GAIA2:
        mine = sorted((e for e in index if e["capability"] == capability and e["in_scope"]), key=lambda e: rank(e["id"]))
        out += [{"source": "gaia2", "id": e["id"], "capability": capability, "support": e["support"]} for e in mine[:STARTER_PER_CAPABILITY]]
    return out


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="fail if the selected starter differs from starter-ids.jsonl")
    ap.add_argument("--world", metavar="ID", help="write one Gaia2 scenario's world (its apps' records) and stop")
    args = ap.parse_args()

    if args.world:
        for capability, sid, data in gaia2_rows():
            if sid == args.world:
                out = LOCAL / "gaia2" / "worlds" / f"{sid}.json"
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps({"id": sid, "capability": capability, "start_time": data["metadata"]["definition"].get("start_time"),
                                           "apps": data["apps"]}, ensure_ascii=False))
                print(out)
                return
        sys.exit(f"{args.world}: no Gaia2 scenario of that id")

    index, briefs, keys = [], [], []
    for capability, sid, data in gaia2_rows():
        entry, brief, key = gaia2_entry(capability, sid, data)
        index.append(entry), briefs.append(brief), keys.append(key)
    write_jsonl(LOCAL / "gaia2" / "index.jsonl", index)
    write_jsonl(LOCAL / "gaia2" / "requests.jsonl", briefs)   # what she is given, with the world (--world ID)
    write_jsonl(LOCAL / "gaia2" / "keys.jsonl", keys)         # evaluator only: the reference actions, the timed events
    chosen = starter(index)
    write_jsonl(LOCAL / "starter.jsonl", chosen)

    graded = json.loads(fetch(MYPC_URL.format("all_tasks_with_grading.json"), LOCAL / "source" / "mypcbench" / "all_tasks_with_grading.json",
                              MYPC["all_tasks_with_grading.json"]).read_text())
    types = json.loads(fetch(MYPC_URL.format("task_types.json"), LOCAL / "source" / "mypcbench" / "task_types.json", MYPC["task_types.json"]).read_text())
    write_jsonl(LOCAL / "mypcbench" / "requests.jsonl", [
        {"id": t["id"], "type": types.get(t["id"]), "category": t["category"], "difficulty": t["difficulty"], "apps": t["apps_involved"],
         "core": set(t["apps_involved"]) <= MYPC_CORE, "request": t["instruction"]} for t in graded])
    write_jsonl(LOCAL / "mypcbench" / "keys.jsonl", [{"id": t["id"], "rubrics": t["grading"]["rubrics"]} for t in graded])  # evaluator only

    scope = [e for e in index if e["in_scope"]]
    print(f"Gaia2: {len(index)} scenarios, {len(scope)} in scope")
    for capability in GAIA2:
        mine = [e for e in scope if e["capability"] == capability]
        print(f"  {capability:13} {len(mine):3} in scope: " + ", ".join(f"{k} {sum(1 for e in mine if e['support'] == k)}" for k in ("answer", "has", "draft", "lacks")))
    print(f"MyPCBench: {len(graded)} tasks, {sum(1 for t in graded if set(t['apps_involved']) <= MYPC_CORE)} within mail, calendar, chat, files and the work suite")
    print(f"starter: {len(chosen)} Gaia2 scenarios -> local/starter.jsonl")

    if args.check:
        tracked = [json.loads(line) for line in (HERE / "starter-ids.jsonl").read_text().splitlines() if line.strip()]
        if tracked != chosen:
            sys.exit("starter-ids.jsonl is not the starter this extractor selects")
        print("starter-ids.jsonl matches")


if __name__ == "__main__":
    main()
