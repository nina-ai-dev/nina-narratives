#!/usr/bin/env python3
"""The car's interlock as her rules read it, made from the one table: fields/car-conditions.yaml to
policy/latch/conditions.llp.

    ontology/tools/conditions.py            write it
    ontology/tools/conditions.py --check    exit 1 when the file is not what the table gives

For each deed on a class the table has a row for, every state of the car (interfaces/car/car_state) is in one of two
facts: refuses(deed, class, state) where a row refuses it, admits(deed, class, state) where none does, so that no rule
of hers asks for the absence of a row. A row that is asked_only bars no request (admits), and her own idea of it is
not carried out (unoffered).

It stops, and writes nothing, on what her rules could only get wrong: a row for some things of a class (`of`: a rule
speaks of the class, and would refuse the others with it), and a refused state she has no word for (facts.llp:
state_word). Either is a change of the unit, not of this file.
"""
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(HERE, "fields", "car-conditions.yaml")
STATE = os.path.join(os.path.dirname(HERE), "interfaces", "car", "car_state.llp")
WORDS = os.path.join(HERE, "policy", "latch", "facts.llp")
OUT = os.path.join(HERE, "policy", "latch", "conditions.llp")
HEAD = """\
% ontology/policy/latch, the conditions: which deed on which class is barred in which state of the car. DERIVED by
% ontology/tools/conditions.py from ontology/fields/car-conditions.yaml, which has the reason for each row and the
% owner's word for it: do not edit. For each deed on a class with a row, every state of the car stands in one fact.
catalog onto_latch_conditions 1.
"""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def states():
    return re.search(r"^type car_state \{([^}]*)\}", read(STATE), re.M).group(1).split()


def worded():
    return set(re.findall(r"\bstate_word\((\w+),", re.sub(r"%.*", "", read(WORDS))))


def render(rows, family, words):
    refused, unoffered, order = {}, {}, []
    for i, row in enumerate(rows, 1):
        key = (row["deed"], row["class"])
        if "of" in row:
            raise ValueError(f"row {i}: {row['deed']} on some of the class {row['class']} (of: {row['of']}): her rules speak of the class")
        if key not in order:
            order.append(key)
        where = {"refused": refused, "asked_only": unoffered}[row["gives"]]
        where.setdefault(key, set()).update(row["car"])
        if row["gives"] == "refused" and set(row["car"]) - words:
            raise ValueError(f"row {i}: refused in {sorted(set(row['car']) - words)}, and she has no word for it (state_word)")
    lines = []
    for deed, cls in order:
        facts = [f"{'refuses' if s in refused.get((deed, cls), ()) else 'admits'}({deed}, {cls}, {s})." for s in family]
        facts += [f"unoffered({deed}, {cls}, {s})." for s in family if s in unoffered.get((deed, cls), ())]
        for at in range(0, len(facts), 2):
            lines.append(" ".join(facts[at:at + 2]))
    return HEAD + "\n".join(lines) + "\n"


def main(argv):
    try:
        text = render(yaml.safe_load(read(TABLE))["rows"], states(), worded())
    except ValueError as e:
        print(f"conditions.py: {e}")
        return 1
    if "--check" in argv:
        same = os.path.exists(OUT) and read(OUT) == text
        print("conditions.llp " + ("is what the table gives" if same else "is not what fields/car-conditions.yaml gives: run ontology/tools/conditions.py"))
        return 0 if same else 1
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"wrote {os.path.relpath(OUT, os.path.dirname(HERE))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
