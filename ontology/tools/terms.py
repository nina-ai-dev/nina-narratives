#!/usr/bin/env python3
"""ontology3: the instances that complete the logic's abstract types, derived from what the modules declare.

A module declares each of its terms once (class(C). property(P). value(V). datatype(D).) and completes no type:
`type class {…}` may stand once in a unit, and the modules are many. This writes the instances:

    terms.llp, world.llp                     every module's terms, and all the modules with the logic member
    <group>/terms.llp, world.llp             a group with those below it (the file `layers` orders them)
    <group>/<module>/sim/terms.llp,          the module alone: its own terms and those of others that it names, the
    named.llp, world.llp                     declarations of those others, and the world that loads them

and it refuses (exit 1, nothing written) when a term is declared twice, in two modules or as two types, when a
statement names a term nobody declares or puts one where another type is asked, when a statement names a term of a
group above its module's, or when a module's `% needs:` is not the modules whose terms it names.

    ontology/tools/terms.py            write
    ontology/tools/terms.py --check    say whether the written files are current
"""
import collections, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
O3 = os.path.dirname(HERE)
sys.path.insert(0, O3)
import model  # noqa: E402

TYPES = ["class", "property", "value", "datatype"]
WIDTH = 118


def signatures(root=O3):
    text = open(os.path.join(root, "logic", "logic.llp")).read()
    return {m.group(1): [a.strip() for a in m.group(2).split(",")] for m in re.finditer(r"^bwd (\w+)\(([^)]*)\)", text, re.M)}


def groups(root=O3):
    """→ [(group, [module])]: the groups of the file `layers`, lowest first, and the modules in each."""
    names = [l.strip() for l in open(os.path.join(root, "layers")) if l.strip() and not l.startswith("#")]
    return [(g, sorted(d for d in os.listdir(os.path.join(root, g)) if vocabulary_module(os.path.join(root, g, d, d + ".llp"))))
            for g in names]


def vocabulary_module(path):
    """A module of the vocabulary: its own file declares the four abstract types. A group may also hold units of her
    rules (policy/security), which are not."""
    return os.path.exists(path) and re.search(r"^types \(class property value datatype\)\.", open(path).read(), re.M) is not None


def modules(root=O3):
    return [m for _, ms in groups(root) for m in ms]


def where(root=O3):
    """→ {module: its directory under the root}, {module: the number of its layer}."""
    gs = groups(root)
    return {m: os.path.join(g, m) for g, ms in gs for m in ms}, {m: i for i, (_, ms) in enumerate(gs) for m in ms}


def read(root=O3):
    """→ signatures, {module: facts}, {term: (type, module)}, problems."""
    sig = signatures(root)
    at, layer = where(root)
    facts = {m: model.facts_of(os.path.join(root, at[m], "facts.llp")) for m in modules(root)}
    declared, problems = {}, []
    for m, f in facts.items():
        for t in TYPES:
            for (x,) in f.get(t, ()):
                if x in declared:
                    problems.append(f"{x}: declared a {declared[x][0]} in {declared[x][1]} and a {t} in {m}")
                declared[x] = (t, m)
    for m, f in facts.items():
        for rel, rows in f.items():
            if rel not in sig:
                problems.append(f"{m}: {rel} is no relation of the logic member")
                continue
            for row in rows:
                for a, t in zip(row, sig[rel]):
                    if t in TYPES and declared.get(a, (None,))[0] != t:
                        problems.append(f"{m}: {rel}({', '.join(row)}): {a} is " +
                                        (f"a {declared[a][0]}, not a {t}" if a in declared else f"declared by no module (a {t} is asked)"))
    for m, f in facts.items():
        named = {a for rel, rows in f.items() if rel in sig for row in rows for a, t in zip(row, sig[rel]) if t in TYPES and a in declared}
        needs = sorted({declared[a][1] for a in named} - {m})
        up = sorted(n for n in needs if layer[n] > layer[m])
        if up:   # the layers: nothing below names what is above
            rows = [f"{rel}({', '.join(row)})" for rel, rows in f.items() if rel in sig for row in rows
                    if any(t in TYPES and a in declared and layer[declared[a][1]] > layer[m] for a, t in zip(row, sig[rel]))]
            problems.append(f"{m}: {len(rows)} statements name a term of a group above its own ({' '.join(up)}): {'; '.join(rows[:3])}")
        line = re.search(r"^% needs: (.*)$", open(os.path.join(root, at[m], m + ".llp")).read(), re.M)
        stated = sorted(set(line.group(1).split()) - {"logic"}) if line else None
        if stated != needs:
            problems.append(f"{m}: `% needs:` says {stated}, its statements name terms of {needs}")
    return sig, facts, declared, problems


def type_block(by_type):
    out = []
    for t in TYPES:
        names = sorted(by_type.get(t, ()))
        if not names:
            out.append(f"type {t} {{}}.")   # this instance has none: it says so, and the type is complete
            continue
        lines, cur = [], f"type {t} {{"
        for x in names:
            if len(cur) + 1 + len(x) > WIDTH:
                lines.append(cur)
                cur = " "
            cur += ("" if cur.endswith("{") else " ") + x
        out.append("\n".join(lines + [cur + "}."]))
    return "\n".join(out) + "\n"


def files(root=O3):
    sig, facts, declared, problems = read(root)
    out = {}
    every = collections.defaultdict(set)
    for x, (t, _) in declared.items():
        every[t].add(x)
    out["terms.llp"] = ("% ontology3: every term of every module, by type: the instance that completes the logic's abstract types for\n"
                        "% the whole vocabulary. DERIVED from the modules' declarations by tools/terms.py: do not edit.\n"
                        "catalog o3_terms 1.\n" + type_block(every))
    ms = modules(root)
    at, layer = where(root)
    out["world.llp"] = ("% ontology3, all of it: the logic member, every module, and their terms. Load it with metisc or metispy.\n"
                        "% DERIVED by tools/terms.py: do not edit.\ncatalog o3_world 1.\nlayers (dyn).\nstages (act).\n"
                        'include "terms.llp".\ninclude "logic/logic.llp".\n' +
                        "".join(f'include "{at[m]}/{m}.llp".\ninclude "{at[m]}/facts.llp".\n' for m in ms))
    gs = groups(root)
    for i, (g, _) in enumerate(gs[:-1]):   # a group with those below it stands alone (the highest with all below is the whole)
        cut = [m for m in ms if layer[m] <= i]
        mine = collections.defaultdict(set)
        for x, (t, m) in declared.items():
            if layer[m] <= i:
                mine[t].add(x)
        out[f"{g}/terms.llp"] = (f"% ontology/{g}: the terms of {' and '.join(n for n, _ in gs[:i + 1])}, by type: the instance for this group with\n"
                                 "% those below it. DERIVED by tools/terms.py: do not edit.\n"
                                 f"catalog o3_{g}_terms 1.\n" + type_block(mine))
        out[f"{g}/world.llp"] = (f"% ontology/{g}: {' and '.join(n for n, _ in gs[:i + 1])}, with the logic member: a group stands with only those\n"
                                 "% below it. DERIVED by tools/terms.py: do not edit.\n"
                                 f"catalog o3_{g}_world 1.\nlayers (dyn).\nstages (act).\n"
                                 'include "terms.llp".\ninclude "../logic/logic.llp".\n' +
                                 "".join(f'include "../{at[m]}/{m}.llp".\ninclude "../{at[m]}/facts.llp".\n' for m in cut))
    for m in ms:
        mine = collections.defaultdict(set)
        for rel, rows in facts[m].items():
            for row in rows:
                for a, t in zip(row, sig.get(rel, [])):
                    if t in TYPES:
                        mine[t].add(a)
        others = sorted((declared[a][0], a) for t in TYPES for a in mine[t] if declared[a][1] != m)
        lines, cur = [], ""
        for t, a in others:
            x = f"{t}({a})."
            if cur and len(cur) + 1 + len(x) > WIDTH:
                lines.append(cur)
                cur = x
            else:
                cur = (cur + " " + x) if cur else x
        out[f"{at[m]}/sim/terms.llp"] = (f"% ontology/{at[m]} alone: its own terms and those of other modules that it names, by type.\n"
                                     "% DERIVED by tools/terms.py: do not edit.\n"
                                     f"catalog o3_{m}_terms 1.\n" + type_block(mine))
        out[f"{at[m]}/sim/named.llp"] = (f"% ontology/{at[m]} alone: the declarations of the other modules' terms that it names (their own modules\n"
                                     "% make them when all are loaded together). DERIVED by tools/terms.py: do not edit.\n"
                                     f"catalog o3_{m}_named 1.\n" + "\n".join(lines + ([cur] if cur else [])) + "\n")
        out[f"{at[m]}/sim/world.llp"] = (f"% ontology/{at[m]} alone, with the logic member. Load it with metisc or metispy.\n"
                                     "% DERIVED by tools/terms.py: do not edit.\n"
                                     f"catalog o3_{m}_sim 1.\nlayers (dyn).\nstages (act).\n"
                                     f'include "terms.llp".\ninclude "../../../logic/logic.llp".\ninclude "named.llp".\ninclude "../{m}.llp".\ninclude "../facts.llp".\n')
    return out, problems, declared


def main():
    out, problems, declared = files()
    for p in problems[:40]:
        print("BAD " + p)
    if problems:
        print(f"{len(problems)} problems: nothing written")
        return 1
    stale = [k for k, v in out.items() if not os.path.exists(os.path.join(O3, k)) or open(os.path.join(O3, k)).read() != v]
    if "--check" in sys.argv:
        print("current" if not stale else "STALE: " + " ".join(stale[:8]))
        return 1 if stale else 0
    for k in stale:
        os.makedirs(os.path.dirname(os.path.join(O3, k)), exist_ok=True)
        open(os.path.join(O3, k), "w").write(out[k])
    c = collections.Counter(t for t, _ in declared.values())
    print(f"{len(declared)} terms ({', '.join(f'{c[t]} {t}' for t in TYPES)}); {len(stale)} files written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
