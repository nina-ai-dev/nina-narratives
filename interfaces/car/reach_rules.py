#!/usr/bin/env python3
"""A car plugin's rules, held to the one vocabulary of reach (car_reach.yaml).

    interfaces/car/reach_rules.py RULES.llp...      exit 1 and a line for each fault

What is checked, of a unit whose rules settle what a person asks (cmd(V)) against reach(R):
  - it includes the contract's declarations and declares no word of its own for a reading of the family;
  - reach is read ($reach(R)) and never consumed: it is the host's, told anew with every asking;
  - something is done only on free: a rule whose effect is done(V) reads $reach(free) and no other;
  - for every verb there is a rule for free, fixed, barred, absent and unseen. at_end is a verb's own: a deed that
    sets a number has no end that way. A member with no rule would leave the asking unanswered, in silence;
  - every rule of the kind has its sentence (the %% line above it): what she says is the rule's, per verb.
The rules stay the plugin's, one for each verb and reading, because each carries its own sentence.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALWAYS = ("free", "fixed", "barred", "absent", "unseen")


def family(name="reach"):
    text = (HERE / "car_reach.llp").read_text()
    return re.search(r"^type %s \{([^}]*)\}" % name, text, re.M).group(1).split()


def problems(text):
    out, members = [], family()
    code = "\n".join(re.sub(r"(?<!%)%(?!%).*", "", line) for line in text.splitlines())
    if 'include "interfaces/car/car_reach.llp".' not in code:
        out.append("it does not include interfaces/car/car_reach.llp: its readings are not the car's one vocabulary")
    for word in re.findall(r"^\s*pred (\w+)", code, re.M):
        if word in members or word in ("reach", "outcome"):
            out.append(f"pred {word}: a word of its own for a reading the contract declares")
    rules, said = {}, True
    lines = code.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"\s*(\w+)\s*\[\w+\]\s*:\s*(.*?)\s*-o\s*(.*?)\.\s*$", line)
        if not m or "cmd(" not in m.group(2):
            continue
        name, left, right = m.groups()
        verb = re.search(r"(?<![$\w])cmd\((\w+)\)", left)
        if not verb:
            out.append(f"{name}: it reads cmd and does not take it: the asking stays and is answered again")
            continue
        verb = verb.group(1)
        if re.search(r"(?<![$\w])reach\(", left):
            out.append(f"{name}: it consumes reach: the reading is the host's, read with $")
        read = re.findall(r"(?<!\w)reach\((\w+)\)", left)   # read or (the fault above) taken: one line for one fault
        if len(read) != 1:
            out.append(f"{name}: it reads {len(read)} readings of reach, not one")
            continue
        if read[0] not in members:
            out.append(f"{name}: reach({read[0]}) is no member of the family {members}")
            continue
        if "done(" in right and read[0] != "free":
            out.append(f"{name}: done on reach({read[0]}): something is done only on free")
        if "done(" not in right and "refused(" not in right:
            out.append(f"{name}: neither done nor refused: the asking ends in silence")
        if i == 0 or not lines[i - 1].strip().startswith("%%"):
            out.append(f"{name}: no sentence above it")
        if read[0] in rules.setdefault(verb, {}):
            out.append(f"{name}: a second rule for {verb} on reach({read[0]}), after {rules[verb][read[0]]}")
        rules[verb].setdefault(read[0], name)
    if not rules:
        out.append("no rule settles a cmd against reach")
    for verb, have in sorted(rules.items()):
        for member in ALWAYS:
            if member not in have:
                out.append(f"{verb}: no rule for reach({member}): asked then, it is answered with nothing")
    return out


def main(argv):
    bad = 0
    for arg in argv:
        why = problems(Path(arg).read_text())
        bad += bool(why)
        print(f"{arg}: " + ("; ".join(why) if why else "ok"))
    return 1 if bad or not argv else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
