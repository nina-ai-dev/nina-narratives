#!/usr/bin/env python3
"""ontology3, step 2: write the modules from ontology2 and the plan (plan/*.yaml, read by plan.py).

Every statement of ontology2 whose terms are all kept becomes a statement of the united vocabulary, in the typed
relations of logic/logic.llp, under the united names, in the module of its subject. Each term is declared once, in
its module. What cannot be said (a term that is left out, a statement about a property itself) is counted in
MERGE.md, never silently changed. tools/terms.py then derives the instances' types.

    python -I ontology3/tools/merge.py

This tool, plan.py and plan/ are the bootstrap's: once the result is accepted the modules are kept by hand.
"""
import collections, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
O3 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import plan  # noqa: E402

WIDTH = 118
CONSUMED = {"skos_broader", "skos_narrower"}   # they are the class tree now, with names.yaml's kinds_of
UNARY = ["object_property", "datatype_property", "annotation_property", "functional", "inverse_functional",
         "transitive", "symmetric", "asymmetric", "reflexive", "irreflexive"]


def main():
    p = plan.Plan()
    if p.problems:
        sys.exit("\n".join(p.problems))
    consumed = CONSUMED | set(p.names.get("aliases", [])) | set(p.names.get("kinds_of", []))
    F = p.F
    left = collections.Counter()
    problems = []

    def kind(a):
        return ("C" if a in p.cls else "V" if a in p.ind else "P" if a in p.props else "D" if a in p.dtypes
                else "B" if re.match(r"^(exactly|min|max)_\d+$", a) else "-")

    def n(a):
        return a if kind(a) == "B" else p.name[a]

    facts = set()   # (relation, args)

    def say(rel, *args):
        facts.add((rel, tuple(args)))

    def each(rel, shapes, same_ok=False):
        """ontology2's relation rel → the typed relation for each shape of its arguments' kinds."""
        for row in F[rel]:
            ks = "".join(kind(a) for a in row)
            if "-" in ks:
                left["names a term that is left out"] += 1
            elif ks not in shapes:
                left[f"{rel} of {ks}: not a statement the united vocabulary has"] += 1
            else:
                args = tuple(n(a) for a in row)
                if not same_ok and len(args) == 2 and args[0] == args[1]:
                    left["says a term of itself, once two names are one"] += 1
                else:
                    say(shapes[ks], *args)

    # the class tree is the plan's: the vocabularies' subclass, broader and included-in statements, the top
    for a, b in p.usub:
        say("sub_class", a, b)
    for a, b in p.disjoint:
        say("disjoint", a, b)
    each("disjoint", {"CC": "disjoint"}, same_ok=True)   # a class disjoint with itself is for the check to find
    for rel in ("union_of", "sub_union", "iff_all"):
        each(rel, {"CC": rel})
    each("one_of", {"CV": "one_of"})
    for c, i in p.member:
        say("member", n(c), n(i))
    for a, b in F["sub_class"]:
        if a in p.dtypes and b in p.dtypes and n(a) != n(b):
            say("sub_datatype", n(a), n(b))
    for rel in UNARY:
        each(rel, {"P": rel})
    each("sub_property", {"PP": "sub_property"})
    each("inverse", {"PP": "inverse"}, same_ok=True)
    each("property_disjoint", {"PP": "property_disjoint"}, same_ok=True)
    # A property united from several is whatever any of them was: its domain is the union of theirs. Stated alike by
    # all, a domain stays; stated by each but differently, the domains are alternatives (…_union); stated by only
    # some, it is what the property is meant for and no more (…_includes).
    by_name = collections.defaultdict(set)
    for a in p.props:
        by_name[n(a)].add(a)
    widened = collections.defaultdict(set)

    def unite(hard, union, soft, out):
        """out: kind of the class argument → (hard, union, soft) relation names of the united vocabulary."""
        H, U = collections.defaultdict(set), collections.defaultdict(set)
        for rel, into in ((hard, H), (union, U)):
            for a, c in F[rel]:
                if kind(a) == "P" and kind(c) in out:
                    into[a].add((kind(c), n(c)))
                elif kind(a) == "P" or kind(c) != "-":
                    left["names a term that is left out"] += 1
        for q, atoms in by_name.items():
            stated = {a: (frozenset(H[a]), frozenset(U[a])) for a in atoms}
            if len(set(stated.values())) == 1:
                level = None
            elif all(h or u for h, u in stated.values()):
                level = 1
            else:
                level = 2
            if level:
                widened[(hard, level)].add(q)
            for a in atoms:
                for k, c in H[a]:
                    say(out[k][level or 0], q, c)
                for k, c in U[a]:
                    say(out[k][max(level or 1, 1)], q, c)
        for a, c in F[soft]:
            if kind(a) == "P" and kind(c) in out:
                say(out[kind(c)][2], n(a), n(c))
            else:
                left["names a term that is left out" if "-" in kind(a) + kind(c) else f"{soft} of {kind(a) + kind(c)}: not a statement the united vocabulary has"] += 1

    unite("domain", "domain_union", "domain_includes", {"C": ("domain", "domain_union", "domain_includes")})
    unite("range", "range_union", "range_includes", {"C": ("range", "range_union", "range_includes"),
                                                     "D": ("range_data", "range_data_union", "range_data_includes")})
    each("only", {"CPC": "only", "CPD": "only_data"})
    each("iff_only", {"CPC": "iff_only"})
    each("has_value", {"CPV": "has_value"})
    each("card", {"CPB": "card"})
    each("qcard", {"CPBC": "qcard"})
    for rel in ("some", "iff_some", "iff_has_value", "iff_card", "iff_qcard"):
        each(rel, {})
    provenance = set(p.names.get("provenance", []))
    for q, s, o in F["holds"]:
        ks = kind(q) + kind(s) + kind(o)
        if q in provenance:
            left["says only which publication or scheme a term is in"] += 1
            continue
        if q in consumed:
            if ks == "PPP" or (kind(s), kind(o)) == ("P", "P"):
                if q != "skos_narrower" and n(s) != n(o):
                    say("sub_property", n(s), n(o))   # DPV states a property's parent with skos:broader
            continue
        if "-" in ks:
            left["names a term that is left out"] += 1
            continue
        shape = {"PVV": "holds", "PCV": "kind_holds", "PVC": "holds_kind", "PCC": "kinds_hold"}.get(ks)
        if not shape:
            left[f"a statement about a property or a datatype itself ({ks[1:]})"] += 1
        elif n(s) == n(o) and s != o:
            left["says a term of itself, once two names are one"] += 1
        else:
            say(shape, n(q), n(s), n(o))
    for rel in ("equivalent_class", "equivalent_property"):
        for a, b in F[rel]:
            if kind(a) != "-" and kind(b) != "-" and n(a) != n(b):
                problems.append(f"{rel}({a}, {b}): two names for one term: merge them in names.yaml")
    for u in p.names.get("unsay", []):
        rel, a = re.match(r"(\w+)\(([^)]*)\)$", u["fact"]).groups()
        row = (rel, tuple(x.strip() for x in a.split(",")))
        if row not in facts:
            problems.append(f"names.yaml unsays what nothing says: {u['fact']}")
        facts.discard(row)
        left["left out by decision (names.yaml, unsay)"] += 1
    if problems:
        sys.exit("\n".join(problems))

    # ── each term's module, its declaration, and its statements ──
    classes = set(p.classes)
    props = {p.name[a] for a in p.props}
    values = {p.name[a] for a in p.ind}
    dtypes = {p.name[a] for a in p.dtypes}
    core = p.modules["no_domain"]

    def module(t):
        return p.module.get(t) if t in classes else p.pmodule.get(t) if t in props else \
            p.vmodule.get(t, core) if t in values else core

    subject = {"member": 1, "holds": 1, "kind_holds": 1, "holds_kind": 1, "kinds_hold": 1}
    of = collections.defaultdict(list)   # term → its statements
    for rel, args in facts:
        of[args[subject.get(rel, 0)]].append((rel, args))
    order = list(p.modules["modules"])
    terms = {m: {"class": [], "property": [], "value": [], "datatype": []} for m in order}
    for t in classes: terms[module(t)]["class"].append(t)
    for t in props: terms[module(t)]["property"].append(t)
    for t in values: terms[module(t)]["value"].append(t)
    for t in dtypes: terms[core]["datatype"].append(t)

    def tree_order(mod):
        """The module's classes, each parent before its children where the parent is in the module."""
        mine = set(terms[mod]["class"])
        kids = collections.defaultdict(list)
        tops = []
        for c in sorted(mine):
            ps = sorted(q for q in p.up[c] if q in mine)
            (kids[ps[0]] if ps else tops).append(c)
        out, todo = [], list(reversed(tops))
        while todo:
            c = todo.pop()
            out.append(c)
            todo.extend(reversed(kids[c]))
        return out

    def lines(t, decl):
        parts = [f"{decl}({t})."] + [f"{rel}({', '.join(a)})." for rel, a in sorted(of.get(t, []))]
        out, cur = [], ""
        for x in parts:
            if cur and len(cur) + 1 + len(x) > WIDTH:
                out.append(cur)
                cur = "  " + x
            else:
                cur = (cur + " " + x) if cur else x
        return out + [cur]

    sizes = {}
    for mod in order:
        d = os.path.join(O3, mod)
        os.makedirs(os.path.join(d, "sim"), exist_ok=True)
        t = terms[mod]
        mine = set().union(*t.values())
        named = {a for x in mine for _, args in of.get(x, []) for a in args if not re.match(r"^(exactly|min|max)_\d+$", a)}
        needs = sorted({module(a) for a in named - mine}, key=order.index)
        open(os.path.join(d, mod + ".llp"), "w").write(
            f"% ontology3/{mod}: {p.modules['modules'][mod]['holds']}.\n"
            f"% Its terms and what is stated of them are in facts.llp; the rules that read them are the logic member's, over\n"
            f"% the four abstract types an instance completes (sim/world.llp: this module alone).\n"
            f"% needs: logic{''.join(' ' + m for m in needs)}\ncatalog o3_{mod} 1.\ntypes (class property value datatype).\n")
        text = [f"% ontology3/{mod}: {p.modules['modules'][mod]['holds']}. Each term it declares, and what is stated of it.",
                f"catalog o3_{mod}_facts 1."]
        nf = 0
        for title, decl, names in (("classes, each under its parent", "class", tree_order(mod)),
                                   ("properties", "property", sorted(t["property"])),
                                   ("values", "value", sorted(t["value"])),
                                   ("datatypes", "datatype", sorted(t["datatype"]))):
            if not names:
                continue
            text.append(f"\n% ── {title} ──")
            for x in names:
                ls = lines(x, decl)
                text += ls
                nf += 1 + len(of.get(x, []))
        open(os.path.join(d, "facts.llp"), "w").write("\n".join(text) + "\n")
        sizes[mod] = (len(t["class"]), len(t["property"]), len(t["value"]), len(t["datatype"]), nf)
    with open(os.path.join(O3, "MERGE.md"), "w") as f:
        f.write("# ontology3: what the merge wrote, and what it left out\n\nWritten by `tools/merge.py`.\n\n"
                "| module | classes | properties | values | datatypes | statements |\n|---|---:|---:|---:|---:|---:|\n")
        for mod in order:
            f.write(f"| `{mod}` | " + " | ".join(str(x) for x in sizes[mod]) + " |\n")
        f.write(f"| all | " + " | ".join(str(sum(s[i] for s in sizes.values())) for i in range(5)) + " |\n")
        f.write("\nStatements of ontology2 that did not become statements here, by why:\n\n| why | statements |\n|---|---:|\n")
        for k, c in left.most_common():
            f.write(f"| {k} | {c} |\n")
        f.write("\nA property united from several is whatever any of them was, so its domain and range are the union of "
                "theirs. Where the united properties stated them differently:\n\n")
        for (rel, level), names in sorted(widened.items()):
            f.write(f"- {rel}, {'stated by each, differently: alternatives (…_union)' if level == 1 else 'stated by only some: kept as what it is meant for (…_includes)'}: "
                    f"{len(names)}: {', '.join(f'`{x}`' for x in sorted(names))}\n")
    for mod in order:
        print(f"{mod:14} classes {sizes[mod][0]:5}  properties {sizes[mod][1]:5}  values {sizes[mod][2]:5}  statements {sizes[mod][4]:6}")
    print("left out:", sum(left.values()))


if __name__ == "__main__":
    main()
