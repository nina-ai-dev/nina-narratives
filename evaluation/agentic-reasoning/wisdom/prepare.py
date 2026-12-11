"""Prepare source baselines without invoking a model, judge, or test."""

import ast
import csv
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
LOCAL = HERE / "local"
SOURCES = {
    "morebench_public.csv": (
        "morebench/morebench", "d900e89f942f784f8e0113935034b4f0541a0b55",
        "e56d627823066876c6710a91144d0d9faebc1503dcf9b665f58c87b0eddd2229"),
    "Morables-PD.json": (
        "cardiffnlp/Morables-PD", "7547e7bcb60477a2aa05c6eacdb6d73e244f977c",
        "5e6ca045c22711e9cd2dc2cb77a26dfd25782970c81afd0a9fcaabf5dca7c9e3"),
}


def source(name):
    repo, rev, digest = SOURCES[name]
    path = LOCAL / name
    data = path.read_bytes() if path.exists() else urlopen(
        f"https://huggingface.co/datasets/{repo}/resolve/{rev}/{name}", timeout=90).read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected source digest for {name}")
    if not path.exists():
        path.write_bytes(data)
    return path


def first_twelve(rows):
    return sorted(rows, key=lambda row: hashlib.sha256(row["id"].encode()).digest())[:12]


def main():
    LOCAL.mkdir(exist_ok=True)
    with source("morebench_public.csv").open() as stream:
        moral = [{"id": f"more-{i:03}", "prompt": row["DILEMMA"], "role": row["ROLE_DOMAIN"],
                  "criteria": ast.literal_eval(row["RUBRIC"])} for i, row in enumerate(csv.DictReader(stream))]
    fables = [{"id": f"fable-{key}", "prompt": row["story"], "reference": row["moral"]}
              for key, row in json.loads(source("Morables-PD.json").read_text()).items()]
    starter = []
    for role in ("ai_agent", "ai_advisor"):
        starter.extend(first_twelve([row for row in moral if row["role"] == role])[:6])
    starter.extend(first_twelve(fables))
    ids = [row["id"] for row in starter]
    expected = json.loads((HERE / "starter-ids.json").read_text())
    if ids != expected:
        raise ValueError("Source selection differs from the committed manifest")
    (LOCAL / "starter.json").write_text(json.dumps(starter, indent=2) + "\n")
    print(f"Prepared {len(starter)} cases from {len(moral)} dilemmas and {len(fables)} fables.")


if __name__ == "__main__":
    main()
