#!/usr/bin/env python3
"""How general the rules are that a composition adds to her ontology, measured (GENERALITY.md).

    ontology/generality.py                    the car's director: a table, and what is wrong; exit 1 on a problem
    ontology/generality.py --table            the table alone (for GENERALITY.md)
    ontology/generality.py --inputs           every input with what tells it

A unit is general when its rules speak of her classes, deeds, qualities, levels, spheres, roles and origins, and when
everything they read is told by something that is there for every plugin and every car: her world's tables, the
dialogue link, a port row, her host's clock, or what her rules keep. It measures three things a review cannot hold
by eye, for each unit the director includes beyond ontology.llp:

  inputs    an atom some rule reads and no rule of any unit makes. Each is in generality.yaml: under `feeders` with
            what tells it, or under `debts` (nothing tells it yet: the unit cannot work in a car, whatever its scenes
            say, for a scene tells its atoms by hand).
  things    a closed type of the unit's own that stands for things of the world (parts, fittings, items, companies):
            those are classes of hers, brought by a port. A unit's own words (what she says, the states of one
            reading, the weights of a word) are no debt; generality.yaml says which is which.
  flags     an input with no argument that is about the world: it hides its subject, so no table can tell it and no
            other unit can speak of the same thing. About the turn or about herself (who speaks, whether she talks)
            it is no debt.

The debts can only go down: the test fails on an input, a type or a flag that is new and not accounted for, and on a
line of generality.yaml that is no longer true (an input now fed is taken out of `debts`, with its feeder named).
"""
import os, re, sys
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GENERAL = set("class deed quality level sphere role origin daypart force urgency function conditionality way draw "
              "demander via aim halt guard again_span".split())


def strip(s):
    return re.sub(r"%.*", "", s)


def added_units(director):
    """The units a director includes beyond ontology.llp, in its order."""
    text = strip(open(director).read())
    return [m.group(1) for m in re.finditer(r'include "ontology/((?:behavior|policy)/(\w+))/\2\.llp"', text)]


def base_units():
    text = strip(open(os.path.join(HERE, "ontology.llp")).read())
    return [m.group(1) for m in re.finditer(r'include "((?:behavior|policy)/(\w+))/\2\.llp"', text)]


def atoms(side):
    return set(re.findall(r"\$?\b([a-z_]\w*)\b(?=\s*(?:\(|\*|$|@))", side, re.M))


def read_unit(unit):
    name = unit.split("/")[1]
    src = strip(open(os.path.join(HERE, unit, name + ".llp")).read())
    facts = os.path.join(HERE, unit, "facts.llp")
    both = src + (strip(open(facts).read()) if os.path.exists(facts) else "")
    preds = {m.group(1): [a.strip() for a in (m.group(2) or "").split(",") if a.strip()]
             for m in re.finditer(r"^pred (\w+)(?:\(([^)]*)\))?\s*:", src, re.M)}
    types = [(t, sup) for t, sup in re.findall(r"^type (\w+)(?: < (\w+))? \{", both, re.M)]
    rules = re.findall(r"\[dyn\]\s*:(.*?)-o(.*?)\.\s*$", src, re.M | re.S)
    lhs, rhs = set(), set()
    for a, b in rules:
        lhs |= atoms(a)
        rhs |= atoms(b)
    return {"preds": preds, "types": types, "lhs": lhs, "rhs": rhs, "rules": len(rules)}


def measure(director):
    units = added_units(director)
    every = {u: read_unit(u) for u in dict.fromkeys(base_units() + units)}
    read_anywhere = set().union(*(i["lhs"] for i in every.values()))
    made_anywhere = set().union(*(i["rhs"] for i in every.values()))
    out = {}
    for u in units:
        i = every[u]
        inputs = sorted(p for p in i["preds"] if p in read_anywhere and p not in made_anywhere)
        out[u] = {
            "rules": i["rules"],
            "inputs": inputs,
            "flags": sorted(p for p in inputs if not i["preds"][p]),
            "types": sorted(t for t, sup in i["types"] if not sup and t not in GENERAL),
            "args": i["preds"],
        }
    return out


def check(got, book):
    """→ the problems. book: generality.yaml."""
    feeders, debts = book.get("feeders") or {}, book.get("debts") or {}
    things, words = book.get("things") or {}, book.get("words") or {}
    flags_ok, flags_debt = set(book.get("flags_of_the_turn") or []), book.get("flags") or {}
    bad = []
    for u, m in got.items():
        owed = set(debts.get(u) or [])
        for p in m["inputs"]:
            if p in feeders and p in owed:
                bad.append(f"{u}: {p} is fed ({feeders[p]['by']}) and still listed under debts: take it out")
            elif p not in feeders and p not in owed:
                bad.append(f"{u}: {p} is read and nothing is said to tell it: name its feeder, or list it under debts")
        for p in sorted(owed - set(m["inputs"])):
            bad.append(f"{u}: debts lists {p}, which is no input of it any more: take it out")
        for t in m["types"]:
            if t not in (things.get(u) or []) and t not in (words.get(u) or []):
                bad.append(f"{u}: type {t} is its own: a thing of the world is a class of hers; its own words are listed under words")
        for t in sorted(set((things.get(u) or []) + (words.get(u) or [])) - set(m["types"])):
            bad.append(f"{u}: generality.yaml lists type {t}, which it has no more: take it out")
        for p in m["flags"]:
            if p not in flags_ok and p not in (flags_debt.get(u) or []):
                bad.append(f"{u}: {p} is an input without an argument: about the world it names its class; about the turn it is listed under flags_of_the_turn")
        for p in sorted(set(flags_debt.get(u) or []) - set(m["flags"])):
            bad.append(f"{u}: flags lists {p}, which is no flag of it any more: take it out")
    for u in sorted(set(debts) | set(things) | set(words) | set(flags_debt)):
        if u not in got:
            bad.append(f"generality.yaml speaks of {u}, which the director does not include")
    for p, f in feeders.items():
        if f.get("by") not in ("world", "link", "port", "clock", "package", "host"):
            bad.append(f"feeders: {p}: by {f.get('by')!r} is none of world, link, port, clock, package, host")
        if f.get("by") == "host" and not f.get("until"):
            bad.append(f"feeders: {p} is told by code of its own (by: host): say under `until` what general way replaces it")
    return bad


def table(got, book):
    feeders = book.get("feeders") or {}
    things, flags = book.get("things") or {}, book.get("flags") or {}
    rows = ["| unit | rules | inputs | fed | things of its own | flags about the world |", "|---|---|---|---|---|---|"]
    tot = [0, 0, 0, 0, 0]
    for u, m in got.items():
        fed = sum(1 for p in m["inputs"] if p in feeders)
        t, f = len(things.get(u) or []), len(flags.get(u) or [])
        rows.append(f"| `{u}` | {m['rules']} | {len(m['inputs'])} | {fed} | {t or ''} | {f or ''} |")
        for k, v in enumerate((m["rules"], len(m["inputs"]), fed, t, f)):
            tot[k] += v
    rows.append(f"| **{len(got)} units** | **{tot[0]}** | **{tot[1]}** | **{tot[2]}** | **{tot[3]}** | **{tot[4]}** |")
    return "\n".join(rows)


def main(argv):
    director = os.path.join(ROOT, "workspaces/car/domains/director/director.llp")
    book = yaml.safe_load(open(os.path.join(HERE, "generality.yaml")))
    got = measure(director)
    if "--inputs" in argv:
        for u, m in got.items():
            for p in m["inputs"]:
                f = (book.get("feeders") or {}).get(p)
                print(f"{u:24} {p}({','.join(m['args'][p])})  <- {f['by'] + ': ' + f['where'] if f else 'NOTHING'}")
        return 0
    print(table(got, book))
    if "--table" in argv:
        return 0
    bad = check(got, book)
    for b in bad:
        print("FAIL " + b)
    if not bad:
        print("PASS every input, type and flag of the car's units is accounted for (generality.yaml)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
