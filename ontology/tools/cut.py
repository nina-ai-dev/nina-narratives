#!/usr/bin/env python3
"""ontology3: a cut, the few classes an image compiles, and how every other class reduces to them.

A rule's variable of type `class` ranges over every class its instance holds, so an image cannot compile the whole
vocabulary (README, "What it costs compiled"). A cut is a hand-written list of classes (`cuts/<name>/cut`); in a
composition it is the capacity's instance, the one place a type gets its members. This derives, for each cut:

    cuts/<name>/terms.llp     the instance: the cut's classes (and no property, value or datatype)
    cuts/<name>/facts.llp     what the whole vocabulary says among them: which is under which (the nearest one of
                              the cut above each), and which are never the same thing (stated as far up as it holds)
    cuts/<name>/world.llp     the cut with the logic member, to load
    cuts/<name>/above.tsv     every other class, the nearest classes of the cut above it, and the classes of the cut
                              it serves (what goes on when a thing of the kind runs: `serves`, stated of kinds and
                              holding below them): the table by which a thing of any class (a plugin's, a
                              provider's) is judged as a class the rules know, and a deed on it as a deed on what
                              it serves (`judged`, below)

The list may also say `@free CLASS NAME…` (names of no class: a closed type's free ones, under a class of the cut)
`@ported CLASS…` (classes of the cut that only a plugin's port brings: in the tree unit they are `type ported < class
{…}`, so an image whose composition says `given: {ported: [ports]}` keeps only those some port reaches, metis-lang
spec 21 §11; the rest its director's sidecar lists as dropped, so a new one moves every image), `@beside PATH TYPE
CLASS…` (classes of the cut written in a file of their own beside the tree unit, as `type TYPE < class {…}`, or
`TYPE<PARENT` for a part of another such type: only a composition that includes the file has them, and no other image
moves), and `@tree PATH` (write the cut once more as a tree unit's facts: `type class`, one `sub_class` each,
`disjoint`; her own rules and their hosts read ../ontology/classes/facts.llp in that form; the table goes beside it,
above.tsv).

    ontology/tools/cut.py            write
    ontology/tools/cut.py --check    say whether the written files are current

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
    return whole_serves(root)[:3]


def whole_serves(root=O3):
    """→ the same, and {kind: what it is stated to serve}."""
    at, _ = terms.where(root)
    classes, up, dis, serves = set(), collections.defaultdict(set), set(), collections.defaultdict(set)
    for m in at:
        f = model.facts_of(os.path.join(root, at[m], "facts.llp"))
        classes |= {c for (c,) in f.get("class", ())}
        for rel in ("sub_class", "iff_all"):       # the logic member's `up`
            for c, d in f.get(rel, ()):
                up[c].add(d)
        for c, d in f.get("union_of", ()):
            up[d].add(c)
        dis |= {tuple(r) for r in f.get("disjoint", ())}
        for p, c, d in f.get("kinds_hold", ()):
            if p == "serves":
                serves[c].add(d)
    above = {}
    for c in classes:
        seen, todo = {c}, [c]
        while todo:
            for p in up[todo.pop()]:
                if p not in seen:
                    seen.add(p)
                    todo.append(p)
        above[c] = seen
    return classes, above, dis, serves


def served(c, cut, above, serves):
    """The classes of the cut a c serves: what the nearest kinds above it (itself first) are stated to serve."""
    stating = [a for a in above[c] if serves.get(a)]
    near = [a for a in stating if not any(q != a and a in above[q] for q in stating)]
    return sorted({d for a in near for d in serves[a]} & cut)


def judged(above_row, serves_row):
    """The one class of the cut a deed on a class is judged as: what it serves, else the nearest class above it;
    None when that is not one class (the one who names the class must say which)."""
    for row in (serves_row, above_row):
        if row:
            return row[0] if len(row) == 1 else None
    return None


def table(text):
    """above.tsv → {class: (the nearest classes of the cut above it, the classes of the cut it serves)}."""
    out = {}
    for line in text.splitlines():
        c, up, sv = (line.split("\t") + ["", ""])[:3]
        out[c] = (up.split(), sv.split())
    return out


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
    classes, above, dis, serves = whole_serves(root)
    out, problems, report, exports = {}, [], {}, {}
    for name in cuts(root):
        text = open(os.path.join(root, "cuts", name, "cut")).read()
        listed, free, tree, ported = [], [], None, []
        beside = collections.OrderedDict()    # path → {(type, its parent): classes}
        for line in text.splitlines():
            words = line.split("#")[0].split()
            if words[:1] == ["@ported"]:    # classes of the cut that only a plugin's port brings (pruned where none does)
                ported += words[1:]
                listed += words[1:]
            elif words[:1] == ["@beside"]:  # classes only a composition that includes this file has (the car's)
                t, _, parent = words[2].partition("<")
                beside.setdefault(words[1], collections.OrderedDict()).setdefault((t, parent or "class"), []).extend(words[3:])
                listed += words[3:]
            elif words[:1] == ["@free"]:      # names of no class of the vocabulary: free ones, under a class of the cut
                free += [(x, words[1]) for x in words[2:]]
            elif words[:1] == ["@tree"]:    # also write the cut as a tree unit's facts (type class, sub_class, disjoint)
                tree = words[1]
            else:
                listed += words
        cut = set(listed)
        apart = {c: path for path, types in beside.items() for cs in types.values() for c in cs}   # class → its own file
        for x, parent in free:
            if x in classes or parent not in cut:
                problems.append(f"cuts/{name}: @free {x}: it is a class of the vocabulary, or {parent} is not in the cut")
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
        for x, parent in free:
            body.append(f"class({x}). sub_class({x}, {parent}).")
        d = f"cuts/{name}"
        out[f"{d}/terms.llp"] = (f"% ontology/{d}: the instance an image compiles: the classes of the cut. DERIVED by tools/cut.py from\n"
                                 f"% the list `cut`: do not edit.\ncatalog o3_cut_{name}_terms 1.\n" +
                                 "\n".join(wrap(sorted(cut | {x for x, _ in free}), first="type class {", then="  ")) + "}.\n"
                                 "type property {}.\ntype value {}.\ntype datatype {}.\n")
        out[f"{d}/facts.llp"] = (f"% ontology/{d}: what the whole vocabulary says among the classes of the cut: the nearest of them above\n"
                                 "% each, and which are never the same thing. DERIVED by tools/cut.py: do not edit.\n"
                                 f"catalog o3_cut_{name}_facts 1.\n" + "\n".join(body) + "\n")
        out[f"{d}/world.llp"] = (f"% ontology/{d} with the logic member. Load it with metisc or metispy. DERIVED by tools/cut.py: do not edit.\n"
                                 f"catalog o3_cut_{name}_world 1.\nlayers (dyn).\nstages (act).\n"
                                 'include "terms.llp".\ninclude "../../logic/logic.llp".\ninclude "facts.llp".\n')
        if tree:   # the same, as a unit of one-parent `sub_class` reads it (a host may read this file by its lines)
            one = {c: nearest(c, cut, above) for c in listed}
            many = sorted(c for c, ps in one.items() if len(ps) > 1)
            if many:
                problems.append(f"cuts/{name}: @tree asks one class above each, and {' '.join(many[:5])} have more")
                continue
            leaning = sorted({c for c, ps in one.items() for p in ps if apart.get(p) not in (None, apart.get(c))} |
                             {a for a, b in said if None not in (apart.get(a), apart.get(b)) and apart[a] != apart[b]})
            if leaning:
                problems.append(f"cuts/{name}: @beside: {' '.join(leaning[:5])}: what is said of it names a class of another file")
                continue

            def stated(path):    # the rows of one file: the tree unit's (None), or one written beside it with what it adds
                at, rows = apart.get, []
                for c in listed:
                    row = [f"sub_class({c}, {p})." for p in one[c]] if at(c) == path else []
                    row += [f"disjoint({a}, {b})." for a, b in said if a == c and path == (at(a) or at(b))]
                    rows += wrap(row, then="  ") if row else []
                return rows
            lines = [f"% {tree.split('/')[-3]}/{tree.split('/')[-2]}, the knowledge: the classes her rules reason with, which is under which, and which are",
                     "% never the same thing. DERIVED by ontology/tools/cut.py from ontology3 (the list cuts/" + name + "/cut, the",
                     "% vocabulary's statements): do not edit. A class, and why it is so, is kept in ontology3's modules.",
                     f"catalog onto_classes_facts 2."]
            lines += wrap([c for c in listed if c not in ported and c not in apart] + [x for x, _ in free], first="type class {", then="  ")
            lines[-1] += "}."
            if ported:   # only a plugin's port brings these: an image keeps those a port reaches (spec 21 §11)
                lines += ["% classes only a plugin's port brings: an image whose composition says given: {ported: [ports]} keeps",
                          "% those a port reaches, and drops the rest with every row naming them (metis-lang spec 21 §11)"]
                lines += wrap(ported, first="type ported < class {", then="  ")
                lines[-1] += "}."
            lines += stated(None)
            lines += ["% free names: a closed type cannot take a new name, but it holds a few free ones"]
            lines += wrap([f"sub_class({x}, {parent})." for x, parent in free])
            exports[os.path.normpath(os.path.join("cuts", name, tree))] = "\n".join(lines) + "\n"
            for path, types in beside.items():
                stem = os.path.splitext(os.path.basename(path))[0]
                lines = [f"% classes/{stem}: more classes of hers, for the compositions that include this file after classes/facts.llp; no other",
                         "% image has them or moves for them. DERIVED by ontology/tools/cut.py (@beside in the list cuts/" + name + "/cut): do not",
                         "% edit. A class, and why it is so, is kept in ontology's modules.", f"catalog onto_classes_{stem} 1."]
                for (t, parent), cs in types.items():
                    lines += wrap(cs, first=f"type {t} < {parent} {{", then="  ")
                    lines[-1] += "}."
                exports[os.path.normpath(os.path.join("cuts", name, path))] = "\n".join(lines + stated(path)) + "\n"
        rows = [(c, nearest(c, cut, above)) for c in sorted(classes - cut)]
        sv = {c: served(c, cut, above, serves) for c, _ in rows}
        out[f"{d}/above.tsv"] = "".join(f"{c}\t{' '.join(ps)}\t{' '.join(sv[c])}\n" for c, ps in rows)
        if tree:   # beside the tree unit's facts, for the hosts that read the tree there
            exports[os.path.normpath(os.path.join("cuts", name, os.path.dirname(tree), "above.tsv"))] = out[f"{d}/above.tsv"]
        report[name] = {"classes": len(cut), "under": sum(len(over[a]) for a in cut), "never": len(never), "stated": len(said),
                        "others": len(rows), "only_top": sorted(c for c, ps in rows if ps in ([], ["thing"])), "cut": cut,
                        "serving": {c: v for c, v in sv.items() if v}, "serves_out": sorted({d for v in serves.values() for d in v} - cut),
                        "never_pairs": never}
    out.update(exports)   # paths that lead out of ontology3 (`..`): the same files, for those who read them there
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
        os.makedirs(os.path.dirname(os.path.join(O3, k)), exist_ok=True)
        open(os.path.join(O3, k), "w").write(out[k])
    for name, r in report.items():
        print(f"cuts/{name}: {r['classes']} classes, {r['under']} under-pairs, {r['never']} never-pairs ({r['stated']} stated); "
              f"{r['others']} other classes reduce to it, {len(r['only_top'])} of them only to `thing`, {len(r['serving'])} serve "
              f"one of its classes; {len(stale)} files written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
