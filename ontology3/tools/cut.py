#!/usr/bin/env python3
"""ontology3: a cut, the few classes an image compiles, and how every other class reduces to them.

A rule's variable of type `class` ranges over every class its instance holds, so an image cannot compile the whole
vocabulary (README, "What it costs compiled"). A cut is a hand-written list of classes (`cuts/<name>/cut`); in a
composition it is the capacity's instance, the one place a type gets its members. This derives, for each cut:

    cuts/<name>/terms.llp     the instance: the cut's classes (and no property, value or datatype)
    cuts/<name>/facts.llp     what the whole vocabulary says among them: which is under which (the nearest one of
                              the cut above each), and which are never the same thing (stated as far up as it holds)
    cuts/<name>/world.llp     the cut with the logic member, to load
    cuts/<name>/above.tsv     every other class, and the nearest classes of the cut above it: the table by which
                              a thing of any class (a plugin's, a provider's) is judged as a class the rules know

    ontology3/tools/cut.py            write
    ontology3/tools/cut.py --check    say whether the written files are current

check.py holds each cut to the whole: among the cut's classes, the cut's own least model says of "under" and of
"never both" exactly what the whole vocabulary's says.
"""
import collections, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
O3 = os.path.dirname(HERE)
sys.path.insert(0, O3)
sys.path.insert(0, HERE)
import model  # noqa: E402
import terms  # noqa: E402

WIDTH = terms.WIDTH


def cuts(root=O3):
    d = os.path.join(root, "cuts")
    return sorted(n for n in os.listdir(d) if os.path.exists(os.path.join(d, n, "cut"))) if os.path.isdir(d) else []


def whole(root=O3):
    """→ the classes, {class: every class above it, itself included}, the stated disjoint pairs."""
    at, _ = terms.where(root)
    classes, up, dis = set(), collections.defaultdict(set), set()
    for m in at:
        f = model.facts_of(os.path.join(root, at[m], "facts.llp"))
        classes |= {c for (c,) in f.get("class", ())}
        for rel in ("sub_class", "iff_all"):       # the logic member's `up`
            for c, d in f.get(rel, ()):
                up[c].add(d)
        for c, d in f.get("union_of", ()):
            up[d].add(c)
        dis |= {tuple(r) for r in f.get("disjoint", ())}
    above = {}
    for c in classes:
        seen, todo = {c}, [c]
        while todo:
            for p in up[todo.pop()]:
                if p not in seen:
                    seen.add(p)
                    todo.append(p)
        above[c] = seen
    return classes, above, dis


def nearest(c, cut, above):
    """The classes of the cut above c that have no other such class below them."""
    over = (above[c] & cut) - {c}
    return sorted(p for p in over if not any(q != p and p in above[q] for q in over))


def wrap(parts, first="", then=""):
    lines, cur = [], first
    for s in parts:
        if cur.strip() and len(cur) + 1 + len(s) > WIDTH:
            lines.append(cur)
            cur = then + s
        else:
            cur = (cur + " " + s) if cur.strip() else cur + s
    return lines + [cur]


def files(root=O3):
    classes, above, dis = whole(root)
    out, problems, report = {}, [], {}
    for name in cuts(root):
        text = open(os.path.join(root, "cuts", name, "cut")).read()
        listed = [x for line in text.splitlines() for x in line.split("#")[0].split()]
        cut = set(listed)
        for x in listed:
            if x not in classes:
                problems.append(f"cuts/{name}: {x} is no class of the vocabulary")
        if len(cut) != len(listed):
            problems.append(f"cuts/{name}: a class is listed twice")
        if problems:
            continue
        never = set()   # pairs of the cut that the whole says are never the same thing
        for a in cut:
            for b in cut:
                if a < b and any((x, y) in dis or (y, x) in dis for x in above[a] for y in above[b]):
                    never.add((a, b))
        over = {a: (above[a] & cut) for a in cut}
        said = sorted((a, b) for a, b in never   # stated as far up as it holds: no pair above it says it already
                      if not any((p, q) != (a, b) and ((p, q) in never or (q, p) in never) for p in over[a] for q in over[b]))
        body = []
        for c in listed:
            body += wrap([f"class({c})."] + [f"sub_class({c}, {p})." for p in nearest(c, cut, above)] +
                         [f"disjoint({a}, {b})." for a, b in said if a == c], then="  ")
        d = f"cuts/{name}"
        out[f"{d}/terms.llp"] = (f"% ontology3/{d}: the instance an image compiles: the classes of the cut. DERIVED by tools/cut.py from\n"
                                 f"% the list `cut`: do not edit.\ncatalog o3_cut_{name}_terms 1.\n" +
                                 "\n".join(wrap(sorted(cut), first="type class {", then="  ")) + "}.\n"
                                 "type property {}.\ntype value {}.\ntype datatype {}.\n")
        out[f"{d}/facts.llp"] = (f"% ontology3/{d}: what the whole vocabulary says among the classes of the cut: the nearest of them above\n"
                                 "% each, and which are never the same thing. DERIVED by tools/cut.py: do not edit.\n"
                                 f"catalog o3_cut_{name}_facts 1.\n" + "\n".join(body) + "\n")
        out[f"{d}/world.llp"] = (f"% ontology3/{d} with the logic member. Load it with metisc or metispy. DERIVED by tools/cut.py: do not edit.\n"
                                 f"catalog o3_cut_{name}_world 1.\nlayers (dyn).\nstages (act).\n"
                                 'include "terms.llp".\ninclude "../../logic/logic.llp".\ninclude "facts.llp".\n')
        rows = [(c, nearest(c, cut, above)) for c in sorted(classes - cut)]
        out[f"{d}/above.tsv"] = "".join(f"{c}\t{' '.join(ps)}\n" for c, ps in rows)
        report[name] = {"classes": len(cut), "under": sum(len(over[a]) for a in cut), "never": len(never), "stated": len(said),
                        "others": len(rows), "only_top": sorted(c for c, ps in rows if ps in ([], ["thing"])), "cut": cut,
                        "never_pairs": never}
    return out, problems, report


def main():
    out, problems, report = files()
    for p in problems:
        print("BAD " + p)
    if problems:
        return 1
    stale = [k for k, v in out.items() if not os.path.exists(os.path.join(O3, k)) or open(os.path.join(O3, k)).read() != v]
    if "--check" in sys.argv:
        print("current" if not stale else "STALE: " + " ".join(stale))
        return 1 if stale else 0
    for k in stale:
        open(os.path.join(O3, k), "w").write(out[k])
    for name, r in report.items():
        print(f"cuts/{name}: {r['classes']} classes, {r['under']} under-pairs, {r['never']} never-pairs ({r['stated']} stated); "
              f"{r['others']} other classes reduce to it, {len(r['only_top'])} of them only to `thing`; {len(stale)} files written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
