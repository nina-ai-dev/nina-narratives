#!/usr/bin/env python3
"""What stands as it should not, as her rules read it, made from the one table: fields/car-amiss.yaml to
policy/amiss/rows.llp.

    ontology/tools/amiss.py            write it
    ontology/tools/amiss.py --check    exit 1 when the file is not what the table gives

A row that is on is a fact for each way it stands and each state of the car: amiss_in(class, stands, state). A row that
is off is none of hers. It stops on a row that is on for a way her rules do not hold dangerous on the way
(policy/accounts unsafe_standing): what is told then has no sentence, and ends by nothing.
"""
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(HERE, "fields", "car-amiss.yaml")
ACCOUNTS = os.path.join(HERE, "policy", "accounts", "facts.llp")
OUT = os.path.join(HERE, "policy", "amiss", "rows.llp")
HEAD = """\
% ontology/policy/amiss, the rows: how a thing of a class must not stand in which state of the car. DERIVED by
% ontology/tools/amiss.py from ontology/fields/car-amiss.yaml, which has the owner's word for each: do not edit.
catalog onto_amiss_rows 1.
"""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def dangerous():
    return set(re.findall(r"\bunsafe_standing\((\w+), (\w+)\)", re.sub(r"%.*", "", read(ACCOUNTS))))


def render(rows, known):
    facts = []
    for i, row in enumerate(rows, 1):
        if row["on"] is not True:
            continue
        for stands in row["stands"]:
            if (row["class"], stands) not in known:
                raise ValueError(f"row {i}: a {row['class']} that is {stands} is on, and her rules do not hold it dangerous (unsafe_standing)")
            facts += [f"amiss_in({row['class']}, {stands}, {state})." for state in row["car"]]
    return HEAD + "\n".join(facts) + "\n"


def main(argv):
    try:
        text = render(yaml.safe_load(read(TABLE))["rows"], dangerous())
    except ValueError as e:
        print(f"amiss.py: {e}")
        return 1
    if "--check" in argv:
        same = os.path.exists(OUT) and read(OUT) == text
        print("rows.llp " + ("is what the table gives" if same else "is not what fields/car-amiss.yaml gives: run ontology/tools/amiss.py"))
        return 0 if same else 1
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"wrote {os.path.relpath(OUT, os.path.dirname(HERE))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
