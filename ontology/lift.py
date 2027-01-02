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
  copies     rules of one shape whose predicates differ, one for one (got_warm, heat ~ got_humid, damp): the same
             rules written again for another type, under other names. A pair keeps at least as many predicates as
             it renames (two units: at least two); a family is reported when at least two pairs share one renaming (or one rule stands word
             for word in two units), and not when it is two reported renamings at once. A candidate for one rule
             over the type, the difference given as facts; or states of one thing, which are not types (listed all
             the same: the person who keeps her ontology decides). Their sentences differ ({Q} in place of a name).

A class is counted where a predicate's argument is declared `class` (an undeclared one: any argument that names a
class); a predicate that shares a class's name (opening(Q), guarding(E, C)) names none.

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


DECL = re.compile(r"^(?:pred|bwd)\s+(\w+)\(([^()]*)\)")
TOKEN = re.compile(r"\$|<>|-o|:-|[A-Za-z_][A-Za-z0-9_]*|\S")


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


def from_a_table(path):
    """Rows made from a table under ontology/fields/: each is a ruling about that class (a door, a lock), written there
    with its reason. Said of the class above it, it would rule what nobody has ruled, so it is not the audit's to lift."""
    head = " ".join(open(path, encoding="utf-8").read(600).replace("%", " ").split())
    return re.search(r"DERIVED by \S+ from ontology/fields/", head) is not None


def read(dirs, classes):
    """→ facts {rel: [(row, path)]}, inherited {rel: {position}}, direct {rel: [rule text]}, rules [(name, text, path)]."""
    facts, inherited, direct, rules = collections.defaultdict(list), collections.defaultdict(set), collections.defaultdict(list), []
    for p in units(dirs):
        ruled = from_a_table(p)
        for s in statements(p):
            if re.match(r"^(catalog|type|types|bwd|pred|weight|namespace|layers|stages|include|provenance|stage|\})\b", s):
                if not s.startswith("stage"):
                    continue
            m = FACT.match(s)
            if m and m.group(1) in TREE:
                continue
            if m and ruled:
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


def declared(dirs):
    """→ {predicate: [the type of each argument]} as her units declare them (pred, bwd); one declared twice with
    other types is left out."""
    out, seen = {}, set()
    for p in units(dirs):
        for s in statements(p):
            m = DECL.match(s)
            if not m:
                continue
            ts = [t.split()[-1] for t in args(m.group(2))]
            if m.group(1) in out and out[m.group(1)] != ts:
                seen.add(m.group(1))
            out[m.group(1)] = ts
    return {k: v for k, v in out.items() if k not in seen}


def atoms(text):
    """→ [(predicate, [args])] of a rule's text, in order; a bare lower-case name outside parentheses is an atom of no
    arguments (on, idle, ok)."""
    out, depth, cur = [], 0, None
    toks = TOKEN.findall(text)
    for i, t in enumerate(toks):
        if t == "(":
            depth += 1
        elif t == ")":
            depth -= 1
        elif depth == 0 and re.match(r"[a-z_]", t):
            cur = (t, [])
            out.append(cur)
        elif depth == 1 and cur is not None and re.match(r"[A-Za-z_]", t):
            cur[1].append(t)
    return out


def named_classes(text, classes, decl):
    """→ the classes a rule names in argument positions: where the argument is declared `class`, or, its predicate
    undeclared, wherever the argument is a class's name."""
    out = set()
    for pred, xs in atoms(text):
        ts = decl.get(pred)
        for i, x in enumerate(xs):
            if x in classes and (ts is None or (i < len(ts) and ts[i] == "class")):
                out.add(x)
    return out


def shape_of(text):
    """→ (its shape, its names): the rule with each lower-case name (a predicate, a constant) and each variable put
    as a slot by first appearance, and the names in that order."""
    toks, names, shape, slot, var = TOKEN.findall(text), [], [], {}, {}
    for t in toks:
        if re.match(r"[a-z_]", t):
            slot.setdefault(t, "n%d" % len(slot))
            names.append(t) if t not in names else None
            shape.append(slot[t])
        elif re.match(r"[A-Z]", t):
            var.setdefault(t, "V%d" % len(var))
            shape.append(var[t])
        else:
            shape.append(t)
    return " ".join(shape), names


def copies(rules, root):
    """→ copies: [(units, the predicates renamed among them, [(rule a, rule b, constants renamed)])], most pairs first.
    Two rules of one shape pair by position when they rename at least one predicate and keep at least as many as they
    rename (across units, at least two), or stand word for word in two units. Within a pair of units, the renamed predicates join into one family
    wherever a pair of rules renames them together (got_warm ~ got_humid with heat ~ damp); a family of one pair of
    rules is left out."""
    preds = lambda text: {p for p, _ in atoms(text)}
    by = collections.defaultdict(list)
    for name, text, path in rules:
        shape, names = shape_of(text)
        by[shape].append((name, os.path.relpath(path, os.path.join(root, "..")), names, preds(text)))
    pairs_of = collections.defaultdict(list)            # (unit, unit) → [(renamed preds, a, b, constants)]
    for rs in by.values():
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                a, b = rs[i], rs[j]
                if a[1] > b[1]:
                    a, b = b, a
                pairs = [(x, y) for x, y in zip(a[2], b[2]) if x != y]
                pp = {x for p in pairs for x in p if x in a[3] | b[3]}
                cc = sorted(tuple(sorted(p)) for p in pairs if p[0] not in a[3])
                if not pp and (cc or a[1] == b[1]):
                    continue                    # constants only: the section above; one unit: not a copy
                if len(pp) // 2 > len(a[3] & b[3]) or (a[1] != b[1] and len(a[3] & b[3]) < 2):
                    continue                    # more renamed than kept (across units: fewer than two kept): alike
                                                # in form only
                pairs_of[(a[1], b[1])].append((pp, (a[0], b[0]), cc))
    out = []
    for units_, ps in pairs_of.items():
        parent = {}
        def find(x):
            while parent.setdefault(x, x) != x:
                x = parent[x]
            return x
        for pp, _, _ in ps:
            pp = sorted(pp)
            for x in pp[1:]:
                parent[find(x)] = find(pp[0])
        fam = collections.defaultdict(list)
        for pp, rr, cc in ps:
            fam[find(min(pp)) if pp else ""].append((rr, cc))
        for root_, members in fam.items():
            if len(members) < 2 and root_:
                continue
            names = sorted(x for x in parent if find(x) == root_) if root_ else []
            out.append((units_, names, members))
    return sorted(out, key=lambda x: (-len(x[2]), x[0], x[1]))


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
    # a predicate's name is never one of a type's constants here, though a type may list it (her port's host_word,
    # pursuit_mark: the names of hers her host reads): rules over two such predicates are copies for another type
    # (below), not rules that differ in a constant
    preds = {m.group(1) for p in units(dirs) for st in statements(p) for m in [DECL.match(st)] if m}
    member = {x: t for x, t in member.items() if x not in preds}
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
    lines.append("rules that differ only in the predicates they name (copies for another type):")
    fams = copies(rules, root)
    for (ua, ub), names, ps in fams:
        counts["copies"] += 1
        lines.append("  %d pairs  %s  %s" % (len(ps), ua if ua == ub else ua + " | " + ub,
                                            " ~ ".join(names) if names else "word for word"))
        for (an, bn), cc in ps[:4]:
            lines.append("           %-26s %-26s %s" % (an, bn, ", ".join("%s ~ %s" % c for c in cc)))
        if len(ps) > 4:
            lines.append("           and %d more" % (len(ps) - 4))
    if not fams:
        lines.append("  none")
    lines.append("rules that name a class of hers:")
    decl = declared(dirs)
    for name, text, path in rules:
        named = sorted(named_classes(text, classes, decl))
        if named:
            lines.append("  %-22s %-30s %s" % (name, " ".join(named), os.path.relpath(path, os.path.join(root, ".."))))
            counts["named"] += 1
    lines.append("%d rules name a class of hers; %d rules are candidates (one sentence), %d kept (they say different "
                 "things); %d families of copies; %d rows redundant, %d liftable, %d near" % (
                     counts["named"], counts["rules"], counts["kept"], counts["copies"], counts["redundant"],
                     counts["lift"], counts["near"]))
    return lines, counts


if __name__ == "__main__":
    dirs = [a for a in sys.argv[1:] if not a.startswith("-")]
    print("\n".join(audit(HERE, dirs or None)[0]))
