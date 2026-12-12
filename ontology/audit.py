#!/usr/bin/env python3
"""audit.py: where an image's ground events come from (methodology/HOME-MODEL.md §8, §11).

A rule grounds once for every combination of its variables' values that the compiler cannot rule out. Two variables
of closed types that no static fact ties ground their product: deed 23 x class 82 is 1,886 events before the rule's
other variables multiply it again. This reads a built image (metisc build . or metisc --link PKG: a directory with
members/<member>/ground.wire) and says, per member and per rule:

  events    how many ground events the rule has (the E lines of ground.wire named rule[X=c,...]);
  variables each variable and how many values it takes in them;
  fill      events / the product of those counts: 100 % means nothing ties any variable to another;
  free      the pairs of variables that take every combination of their values (each with more than one value):
            the pairs no static fact ties;
  flag      BIG: over --events ground events; FREE: a free pair whose product is at least --pair.

    python3 ontology/audit.py devices/build/home.image.v-*            # a table per member, the largest rules first
    python3 ontology/audit.py IMAGE --top 12 --member director        # one member, its twelve largest rules
    python3 ontology/audit.py AFTER --against BEFORE                  # each rule before and after a cure
    python3 ontology/audit.py IMAGE --json                            # the same as JSON
    python3 ontology/audit.py IMAGE --strict                          # exit 1 when a rule is flagged

It reads names only: it does not know a variable's type or which premise could tie two variables. A free pair is
what the image shows, not a proof that a guard exists; the cure is a change to the rule, measured again with this.
"""
import argparse
import itertools
import json
import os
import sys


def split_name(name):
    """rule[X=a,Y=f(b,c)] -> ("rule", [("X", "a"), ("Y", "f(b,c)")]); a name with no brackets has no variables."""
    i = name.find("[")
    if i < 0 or not name.endswith("]"):
        return name, []
    rule, body, parts, depth, start = name[:i], name[i + 1:-1], [], 0, 0
    for j, c in enumerate(body):
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        elif c == "," and depth == 0:
            parts.append(body[start:j])
            start = j + 1
    parts.append(body[start:])
    binds = []
    for p in parts:
        k, eq, v = p.partition("=")
        if eq:
            binds.append((k, v))
    return rule, binds


def event_names(wire):
    """The ground events' names in a ground.wire: the fifth field of each E line."""
    with open(wire, encoding="utf-8") as f:
        for line in f:
            if line.startswith("E "):
                fields = line.split(" ", 5)
                if len(fields) >= 5:
                    yield fields[4].rstrip("\n")


def audit_member(wire):
    """{rule: {"events", "vars": {X: count}, "fill", "free": [[X, Y, product]]}} for one member's ground.wire."""
    rows = {}
    for name in event_names(wire):
        rule, binds = split_name(name)
        r = rows.setdefault(rule, {"events": 0, "values": {}, "tuples": []})
        r["events"] += 1
        for k, v in binds:
            r["values"].setdefault(k, set()).add(v)
        r["tuples"].append(dict(binds))
    out = {}
    for rule, r in rows.items():
        counts = {k: len(v) for k, v in r["values"].items()}
        product = 1
        for n in counts.values():
            product *= n
        free = []
        many = [k for k, n in counts.items() if n > 1]
        for x, y in itertools.combinations(many, 2):
            seen = {(t.get(x), t.get(y)) for t in r["tuples"]}
            if len(seen) == counts[x] * counts[y]:
                free.append([x, y, counts[x] * counts[y]])
        free.sort(key=lambda p: -p[2])
        out[rule] = {"events": r["events"], "vars": counts, "fill": r["events"] / product if product else 1.0,
                     "free": free}
    return out


def audit_image(image):
    """{"image", "bytes", "events", "members": {member: {"events", "rules": {...}}}} for an image directory."""
    members_dir = os.path.join(image, "members")
    if not os.path.isdir(members_dir):
        raise SystemExit(f"audit: {image} is not an image (no members/ in it)")
    members = {}
    for m in sorted(os.listdir(members_dir)):
        wire = os.path.join(members_dir, m, "ground.wire")
        if os.path.isfile(wire):
            rules = audit_member(wire)
            members[m] = {"events": sum(r["events"] for r in rules.values()), "rules": rules}
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(image) for f in fs)
    return {"image": os.path.basename(os.path.normpath(image)), "bytes": size,
            "events": sum(m["events"] for m in members.values()), "members": members}


def flags(rule, events, pair):
    f = []
    if rule["events"] > events:
        f.append("BIG")
    if any(p[2] >= pair for p in rule["free"]):
        f.append("FREE")
    return f


def flagged(report, events, pair):
    """[(member, rule, flags)] of the rules a threshold flags."""
    return [(m, name, fl) for m, mem in report["members"].items() for name, r in mem["rules"].items()
            if (fl := flags(r, events, pair))]


def fmt_vars(r):
    return " x ".join(f"{k} {n}" for k, n in sorted(r["vars"].items(), key=lambda kv: -kv[1])) or "-"


def fmt_free(r, pair):
    return ", ".join(f"{x} x {y} = {n:,}" for x, y, n in r["free"] if n >= pair) or "-"


def render(report, top, events, pair, only=None):
    lines = [f"# {report['image']}: {report['events']:,} ground events, {report['bytes'] / 1e6:.0f} MB on disk", "",
             "| member | ground events | rules | flagged | its largest rule |", "|---|---|---|---|---|"]
    order = sorted(report["members"].items(), key=lambda kv: -kv[1]["events"])
    for m, mem in order:
        big = max(mem["rules"].items(), key=lambda kv: kv[1]["events"], default=(None, None))
        n_flag = sum(1 for r in mem["rules"].values() if flags(r, events, pair))
        largest = f"`{big[0]}` {big[1]['events']:,} = {fmt_vars(big[1])}" if big[0] else "-"
        lines.append(f"| {m} | {mem['events']:,} | {len(mem['rules'])} | {n_flag} | {largest} |")
    for m, mem in order:
        if only and m not in only:
            continue
        rules = sorted(mem["rules"].items(), key=lambda kv: -kv[1]["events"])
        shown = [(n, r) for n, r in rules[:top]] if top else rules
        if not shown:
            continue
        lines += ["", f"## {m}: {mem['events']:,} events in {len(rules)} rules", "",
                  "| rule | events | variables | fill | free pairs | flag |", "|---|---|---|---|---|---|"]
        for name, r in shown:
            lines.append(f"| `{name}` | {r['events']:,} | {fmt_vars(r)} | {r['fill']:.0%} | {fmt_free(r, pair)} | "
                         f"{' '.join(flags(r, events, pair)) or '-'} |")
        rest = sum(r["events"] for _, r in rules[len(shown):])
        if rest:
            lines.append(f"| the other {len(rules) - len(shown)} | {rest:,} | | | | |")
    return "\n".join(lines) + "\n"


def compare(after, before, top, only=None):
    """Each rule before and after, the rules that changed first (the largest fall first)."""
    lines = [f"# {before['image']} -> {after['image']}: {before['events']:,} -> {after['events']:,} ground events "
             f"({before['bytes'] / 1e6:.0f} -> {after['bytes'] / 1e6:.0f} MB)", "",
             "| member | before | after | change |", "|---|---|---|---|"]
    names = sorted(set(before["members"]) | set(after["members"]),
                   key=lambda m: -before["members"].get(m, {"events": 0})["events"])
    for m in names:
        b = before["members"].get(m, {"events": 0})["events"]
        a = after["members"].get(m, {"events": 0})["events"]
        lines.append(f"| {m} | {b:,} | {a:,} | {a - b:+,} |")
    for m in names:
        if only and m not in only:
            continue
        br = before["members"].get(m, {"rules": {}})["rules"]
        ar = after["members"].get(m, {"rules": {}})["rules"]
        rows = []
        for name in set(br) | set(ar):
            b = br.get(name, {"events": 0})["events"]
            a = ar.get(name, {"events": 0})["events"]
            if a != b:
                rows.append((a - b, name, b, a))
        if not rows:
            continue
        rows.sort()
        lines += ["", f"## {m}", "", "| rule | before | after | change | variables after |", "|---|---|---|---|---|"]
        for d, name, b, a in (rows[:top] if top else rows):
            what = fmt_vars(ar[name]) if name in ar else "gone" if name in br else "-"
            lines.append(f"| `{name}` | {b:,} | {a:,} | {d:+,} | {what} |")
        if top and len(rows) > top:
            lines.append(f"| {len(rows) - top} more changed | | | {sum(r[0] for r in rows[top:]):+,} | |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("image", help="an image directory (it has members/<member>/ground.wire)")
    ap.add_argument("--against", metavar="BEFORE", help="another image: each rule before (it) and after (image)")
    ap.add_argument("--member", action="append", help="only this member's rules (may repeat); the totals stay whole")
    ap.add_argument("--top", type=int, default=15, help="the largest rules shown per member (0: all; default 15)")
    ap.add_argument("--events", type=int, default=1000, help="BIG: a rule over this many ground events (default 1000)")
    ap.add_argument("--pair", type=int, default=64, help="FREE: a free pair with at least this product (default 64)")
    ap.add_argument("--json", action="store_true", help="the report as JSON")
    ap.add_argument("--strict", action="store_true", help="exit 1 when a rule is flagged")
    a = ap.parse_args(argv)
    report = audit_image(a.image)
    if a.against:
        sys.stdout.write(compare(report, audit_image(a.against), a.top, a.member))
    elif a.json:
        json.dump(report, sys.stdout, indent=1, sort_keys=True)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(render(report, a.top, a.events, a.pair, a.member))
    bad = flagged(report, a.events, a.pair)
    if a.strict and bad:
        print(f"audit: {len(bad)} rule(s) flagged (over {a.events} events, or a free pair of {a.pair} or more)",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
