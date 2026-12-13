#!/usr/bin/env python3
"""lift.py: what could be said once, higher up the class tree (step 5 of the merge with the united vocabulary: the lifting audit).

    ontology/lift.py                 the audit of her units (ontology/: the vocabulary's modules are not hers): a report; exit 0
    ontology/lift.py DIR...          the same, over the rules and facts of other units too (a plugin's domains)

A relation her rules read through the tree (`applying(D, K) :- above(K, J), applies(D, J).`) holds of a class and
of every class below it. So, at such a position:

  redundant  a row on a class when the same row stands on a class above it: it says nothing more. Taking it out
             changes nothing her rules conclude.
  lift       rows on every class directly below a parent: one row on the parent says the same of all of them, and
             more of the parent itself (a deed on `function` as such, as a plugin may ask it). Only that is new, and
             the audit names it.
  near       rows on all but one or two of a parent's children: lifting would also say it of those (named). That is
             a decision about the world, not a tidying: listed for the person who keeps her ontology, never applied.
  rules      rules whose premises and conclusions differ only in a constant they name (a class, or a value of any
             closed type) AND that say the same sentence (their %% line): one rule over a variable and a row each
             says the same. Rules that say different things are kept apart (what she says is the point of them):
             listed as such, never a candidate.

What reads the relation directly, past the tree (a flaw check, an existence test), is listed with each relation:
a lift is meant for relations read only through it. The audit changes no file; a lift is applied by hand, and kept
only if check.py's ground events do not grow and pysim.py's traces and gen.py's cases are unchanged.
"""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units as units_  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ATOM = re.compile(r"\$?(\w+)\(([^()]*)\)")
FACT = re.compile(r"^(\w+)\(([^()]*)\)\.$")


def strip(line):
    return line.split("%")[0].strip()


FACTS = re.compile(r"^(?:\w+\([^()]*\)\.\s*)+$")
TREE = {"is_a", "sub_class", "disjoint", "within", "above", "apart", "never"}   # the tree itself: what the lifts are read against


def statements(path):
    """→ the file's statements, comments out, one string each (a statement ends with a full stop at a line's end; a
    line of several facts is several statements)."""
    out, cur = [], ""
    for line in open(path):
        s = strip(line)
        if not s:
            continue
        cur = (cur + " " + s).strip()
        if cur.endswith("."):
            if FACTS.match(cur):
                out += re.findall(r"\w+\([^()]*\)\.", cur)
            else:
                out.append(cur)
            cur = ""
    return out


def tree(root):
    """→ her classes, {class: its parents}, {class: its children} (classes/facts.llp: sub_class)."""
    text = open(os.path.join(root, "classes", "facts.llp")).read()
    m = re.search(r"type\s+class\s*\{([^}]*)\}", text)
    classes = set(m.group(1).split())
    up, down = collections.defaultdict(set), collections.defaultdict(set)
    for a, b in re.findall(r"\b(?:sub_class|is_a)\(\s*(\w+)\s*,\s*(\w+)\s*\)", text):
        up[a].add(b)
        down[b].add(a)
    return classes, up, down


def ancestors(c, up):
    seen, todo = set(), [c]
    while todo:
        for p in up.get(todo.pop(), ()):
            if p not in seen:
                seen.add(p)
                todo.append(p)
    return seen


def args(s):
    return [a.strip() for a in s.split(",")] if s.strip() else []


def units(dirs):
    """→ the paths of every .llp of her units under the directories (units.py: the vocabulary's modules left out)."""
    return [p for d in dirs for p in units_.files(d)]


def read(dirs, classes):
    """→ facts {rel: [(row, path)]}, inherited {rel: {position}}, direct {rel: [rule text]}, rules [(name, text, path)]."""
    facts, inherited, direct, rules = collections.defaultdict(list), collections.defaultdict(set), collections.defaultdict(list), []
    for p in units(dirs):
        for s in statements(p):
            if re.match(r"^(catalog|type|types|bwd|pred|weight|namespace|layers|stages|include|provenance|stage|\})\b", s):
                if not s.startswith("stage"):
                    continue
            m = FACT.match(s)
            if m and m.group(1) in TREE:
                continue
            if m:
                facts[m.group(1)].append((tuple(args(m.group(2))), p))
                continue
            if ":-" in s:                               # a backward rule: which relation it reads through the tree
                head, body = s.split(":-", 1)
                atoms = [(n, args(a)) for n, a in ATOM.findall(body)]
                lifted = {b[1] for n, b in atoms if n in ("above", "within") and len(b) == 2 and b[1][:1].isupper()}
                for n, a in atoms:
                    if n in TREE:
                        continue
                    hit = {i for i, x in enumerate(a) if x in lifted}
                    inherited[n] |= hit
                    if not hit:
                        direct[n].append(s)
                continue
            for m in re.finditer(r"(\w+)\s*\[\w+\]\s*:\s*(.*?)(?=(?:\s\w+\s*\[\w+\]\s*:)|$)", s):
                rules.append((m.group(1), m.group(2).strip().rstrip("."), p))
    return facts, inherited, direct, rules


def sentences(dirs):
    """→ {(path, rule): its %% sentence}."""
    out = {}
    for p in units(dirs):
        for line, name in re.findall(r"^\s*%%\s*(.*)\n(?:\s*%[^%].*\n)*\s*(?:qui\s+)?(\w+)\s*\[\w+\]\s*:", open(p).read(), re.M):
            out[(p, name)] = line.strip()
    return out


def closed(dirs):
    """→ {constant: its type} of every closed type the units declare (`type T {a b c}.`); a name in two types is
    left out (it says nothing of which)."""
    seen = collections.defaultdict(set)
    for p in units(dirs):
        for t, body in re.findall(r"\btype\s+(\w+)\s*\{([^}]*)\}", open(p).read()):
            for x in body.split():
                seen[x].add(t)
    return {x: next(iter(ts)) for x, ts in seen.items() if len(ts) == 1}


def audit(root=HERE, dirs=None):
    classes, up, down = tree(root)
    dirs = dirs or [root]
    facts, inherited, direct, rules = read(dirs, classes)
    anc = {c: ancestors(c, up) for c in classes}
    lines, counts = [], collections.Counter()
    for rel in sorted(inherited):
        for pos in sorted(inherited[rel]):
            rows = [r for r, _ in facts.get(rel, []) if len(r) > pos and r[pos] in classes]
            if not rows:
                continue
            groups = collections.defaultdict(set)
            for r in rows:
                groups[r[:pos] + ("_",) + r[pos + 1:]].add(r[pos])
            out = []
            for key, s in sorted(groups.items()):
                show = lambda c: "%s(%s)" % (rel, ", ".join(c if x == "_" else x for x in key))
                for c in sorted(s):
                    above = sorted(anc[c] & s)
                    if above:
                        out.append("  redundant  %-34s %s stands" % (show(c), show(above[0])))
                        counts["redundant"] += 1
                covered = {c for c in classes if ({c} | anc[c]) & s}
                for p in sorted(classes - covered):
                    kids = down.get(p, set())
                    if len(kids) < 2:
                        continue
                    missing = sorted(kids - covered)
                    if not missing:
                        out.append("  lift       %-34s for %s (new: %s itself)" % (show(p), " ".join(sorted(kids & s)) or "what is below", p))
                        counts["lift"] += 1
                    elif len(missing) <= 2 and len(kids) >= 3:
                        out.append("  near       %-34s would also say it of %s" % (show(p), " ".join(missing)))
                        counts["near"] += 1
            reads = sorted({t for t in direct.get(rel, [])})
            lines.append("%s, position %d: %d rows through the tree%s" % (rel, pos + 1, len(rows),
                         "; read directly by %d rule(s): %s" % (len(reads), " | ".join(x[:70] for x in reads[:2])) if reads else ""))
            lines += out or ["  nothing to lift"]
    shape = collections.defaultdict(list)
    tok = re.compile(r"\b[a-z_][a-z0-9_]*\b")
    said = sentences(dirs)
    member = closed(dirs)                     # a constant of a closed type → its type (classes are one such type)
    for c in classes:
        member.setdefault(c, "class")
    for name, text, path in rules:
        named = sorted({t for t in tok.findall(text) if t in member})
        if not named:
            continue
        key = tok.sub(lambda m: "§" + member[m.group(0)] if m.group(0) in member else m.group(0), text)
        shape[key].append((name, named, os.path.relpath(path, os.path.join(root, "..")), said.get((path, name), "")))
    lines.append("rules that differ only in the constants they name (of one closed type each):")
    n = 0
    for key, rs in sorted(shape.items()):
        if len(rs) < 2:
            continue
        n += 1
        by = collections.defaultdict(list)        # one candidate per sentence: rules of the shape that say it
        for r in rs:
            by[r[3]].append(r)
        for line, group in sorted(by.items(), key=lambda x: -len(x[1])):
            one = len(group) > 1
            counts["rules" if one else "kept"] += len(group)
            lines.append("  %d rules  %s  %s" % (len(group), "ONE SENTENCE: a candidate" if one else "kept: it says its own", key[:100]))
            for name, named, path, said_ in group:
                lines.append("           %-22s %-30s %-34s %s" % (name, " ".join(named), path, said_[:60]))
    if not n:
        lines.append("  none")
    lines.append("rules that name a class of hers:")
    for name, text, path in rules:
        named = sorted({t for t in tok.findall(text) if t in classes})
        if named:
            lines.append("  %-22s %-30s %s" % (name, " ".join(named), os.path.relpath(path, os.path.join(root, ".."))))
            counts["named"] += 1
    lines.append("%d rules name a class of hers; %d rules are candidates (one sentence), %d kept (they say different "
                 "things); %d rows redundant, %d liftable, %d near" % (counts["named"], counts["rules"], counts["kept"],
                                                                      counts["redundant"], counts["lift"], counts["near"]))
    return lines, counts


if __name__ == "__main__":
    dirs = [a for a in sys.argv[1:] if not a.startswith("-")]
    print("\n".join(audit(HERE, dirs or None)[0]))
