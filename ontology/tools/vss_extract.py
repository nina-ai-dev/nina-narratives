#!/usr/bin/env python3
"""The car's signal set as a table: what ontology/fields/car.yaml is held to (ontology/test_car_field.py).

A VSS catalogue in its JSON form (COVESA Vehicle Signal Specification: a tree of branches with `children`, and
leaves with `type`, `datatype`, `unit`, `min`, `max`, `allowed`) is written as one line for each leaf:

    path <TAB> type <TAB> datatype <TAB> unit <TAB> min <TAB> max <TAB> allowed words, joined by | <TAB> from

A field that the catalogue does not give is empty. `from` is empty for a signal of COVESA's own catalogue, `agl` for
one AGL's overlay adds and `agl-changed` for one of COVESA's that the overlay changes (fields/vss-overlay.tsv). Descriptions, comments and uuids are left out: the table is for
checking names, types, units and bounds, not for reading. The head of the file says what it was made from (the
file's name, its sha256, the VSS version the catalogue itself states) and under which licence the names come.

    ontology/tools/vss_extract.py CATALOGUE.json                 write ontology/fields/vss.tsv
    ontology/tools/vss_extract.py CATALOGUE.json --check         say whether the written table is made from it
    ontology/tools/vss_extract.py CATALOGUE.json --out FILE      write somewhere else
"""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "fields", "vss.tsv")
OVERLAY = os.path.join(os.path.dirname(HERE), "fields", "vss-overlay.tsv")
FIELDS = ("type", "datatype", "unit", "min", "max", "allowed", "from")
NOTICE = """\
# The signal names, types, units, bounds and allowed words below are taken from the COVESA Vehicle Signal
# Specification (VSS), (c) COVESA and its contributors, under the Mozilla Public License 2.0:
# https://mozilla.org/MPL/2.0/ ; the specification: https://github.com/COVESA/vehicle_signal_specification
# (branch release/6.0 at 20c609bf95c73b51d483fb8f81a099d1d5b73066), as AGL's recipe vss-agl 6.0 builds it with
# its overlay agl_vss_overlay.vspec (meta-agl-demo at d7e72dd3a7905254d1a2b0a0977686b99d919d13; MPL-2.0 by that
# layer's LICENSE, which puts a recipe's sources under the recipe's licence). The rows the overlay adds or changes
# say so in their last column. That licence reading is ours and not a lawyer's.
# This file is under MPL-2.0 as a file. No description of the catalogue is copied into it.
# It is DERIVED by ontology/tools/vss_extract.py: do not edit."""


def leaves(node, path=""):
    """Every leaf under a branch as (path, leaf), in the order of the paths."""
    for name in sorted(node.get("children") or {}):
        child = node["children"][name]
        at = f"{path}.{name}" if path else name
        if child.get("type") == "branch":
            yield from leaves(child, at)
        else:
            yield at, child


def cell(value):
    if value is None:
        return ""
    if isinstance(value, list):
        return "|".join(str(v) for v in value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    return str(value)


def overlay(path=OVERLAY):
    """{path: 'agl' | 'agl-changed'} from the list of what AGL's overlay adds and changes."""
    marks = {"added": "agl", "changed": "agl-changed"}
    rows = [line.split("\t") for line in open(path, encoding="utf-8").read().splitlines() if line and not line.startswith("#")]
    return {p: marks[how] for p, how in rows}


def table(source):
    raw = open(source, "rb").read()
    tree = json.loads(raw)
    rows = list(leaves({"children": tree} if "children" not in tree else tree))
    by = dict(rows)
    marked = overlay()
    missing = sorted(set(marked) - set(by))
    if missing:
        sys.exit(f"{OVERLAY} names signals the catalogue does not have: {missing}")
    for path, leaf in rows:
        leaf["from"] = marked.get(path)
    stated = ".".join(cell(by.get(f"Vehicle.VersionVSS.{part}", {}).get("default")) or "?" for part in ("Major", "Minor"))
    head = [NOTICE,
            f"# made from: {os.path.basename(source)}",
            f"# sha256: {hashlib.sha256(raw).hexdigest()}",
            f"# VSS version, as the catalogue states it: {stated}",
            f"# leaves: {len(rows)}",
            "# path\t" + "\t".join(FIELDS)]
    lines = ["\t".join([path] + [cell(leaf.get(f)) for f in FIELDS]) for path, leaf in rows]
    return "\n".join(head + lines) + "\n"


def read(path=OUT):
    """The written table: {path: {type, datatype, unit, min, max, allowed (a list)}} and its head lines."""
    signals, head = {}, []
    for line in open(path, encoding="utf-8").read().splitlines():
        if line.startswith("#"):
            head.append(line)
            continue
        cells = line.split("\t")
        row = dict(zip(FIELDS, cells[1:] + [""] * len(FIELDS)))
        row["allowed"] = row["allowed"].split("|") if row["allowed"] else []
        signals[cells[0]] = row
    return signals, head


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1 and not ("--out" in argv and len(args) == 2):
        sys.exit(__doc__)
    out = args[1] if "--out" in argv else OUT
    text = table(args[0])
    if "--check" in argv:
        current = os.path.exists(out) and open(out, encoding="utf-8").read() == text
        print("current" if current else f"{out} is not made from {args[0]}")
        sys.exit(0 if current else 1)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"{out}: {sum(1 for line in text.splitlines() if not line.startswith('#'))} leaves")


if __name__ == "__main__":
    main(sys.argv[1:])
