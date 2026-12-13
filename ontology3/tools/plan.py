#!/usr/bin/env python3
"""ontology3, step 1: what the united vocabulary would be, before anything is merged.

Reads ontology2 (the vocabularies as published) and plan/{names,upper,modules}.yaml (the decisions), and reports:
whether every decision names a term that exists, which names still mean two kinds of thing, whether every class
reaches the one top, which classes stand under two upper classes (so which disjointness the tree can carry), and
which module each term falls into. It writes nothing but its report: plan/REPORT.md with --write.

    python -I ontology3/tools/plan.py [--write] [--list WHAT]
"""
import collections, os, re, sys
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
O3 = os.path.dirname(HERE)
ROOT = os.path.dirname(O3)
O2 = os.path.join(ROOT, "ontology2")
sys.path.insert(0, O2)
import model  # noqa: E402  (ontology2's reader of facts)

NOT_A_CLASS = ("owl_", "rdfs_", "rdf_", "sh_")


def snake(local):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", local)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()
    s = re.sub(r"_+", "_", s) or "x"
    return s if s[0].isalpha() else "n" + s


class Plan:
    def __init__(self):
        self.src = yaml.safe_load(open(os.path.join(O2, "sources.yaml")))
        self.names = yaml.safe_load(open(os.path.join(O3, "plan", "names.yaml")))
        self.upper = yaml.safe_load(open(os.path.join(O3, "plan", "upper.yaml")))
        self.modules = yaml.safe_load(open(os.path.join(O3, "plan", "modules.yaml")))
        self.problems = []
        self.read()
        self.kinds()
        self.name_all()
        self.tree()
        self.place()

    # ── ontology2 ──
    def read(self):
        self.iri, self.label = {}, {}
        for m in self.src:
            for line in open(os.path.join(O2, m, "names.tsv")).read().splitlines()[1:]:
                atom, iri, _, label = (line.split("\t") + [""] * 4)[:4]
                self.iri[atom], self.label[atom] = iri, label
        self.F = collections.defaultdict(set)
        for m in self.src:
            for rel, rows in model.facts_of(os.path.join(O2, m, "facts.llp")).items():
                self.F[rel] |= rows
        ours = [n for s in self.src.values() for n in s["ns"]] + list(self.names["foreign"]["keep"])
        self.ours = {a for a, i in self.iri.items() if any(i.startswith(n) for n in ours)}

    def kinds(self):
        F = self.F
        one = lambda rel: {r[0] for r in F[rel]}
        self.dropped = dict(self.names["drop"])
        self.deprecated = one("deprecated")
        gone = set(self.dropped) | self.deprecated | (set(self.iri) - self.ours)
        self.props = (one("property") | one("object_property") | one("datatype_property") | one("annotation_property")) - gone
        self.dtypes = (one("datatype") | {a for a in self.iri if a.startswith("xsd_")}) - set(self.dropped)
        broader = {(s, o) for p, s, o in F["holds"] if p == "skos_broader"} | {(o, s) for p, s, o in F["holds"] if p == "skos_narrower"}
        as_class = {c["family"] for c in self.names["conventions"] if c.get("as_class")}
        made = {i for c, i in F["member"] if c in as_class}
        kinds_of = set(self.names.get("kinds_of", []))
        included = {(s, o) for p, s, o in F["holds"] if p in kinds_of}
        cls = (one("class") | {x for pair in broader for x in pair} | made) - self.props - self.dtypes - gone
        cls = {c for c in cls if not c.startswith(NOT_A_CLASS)}
        # classes of one vocabulary that are datatypes here: a family's members and all below it
        down0 = collections.defaultdict(set)
        for a, b in F["sub_class"]:
            down0[b].add(a)
        for d in self.names.get("datatypes", []):
            fam = self.above_of(d["family"], down0) | {i for c, i in F["member"] if c == d["family"]}
            fam |= {x for f in list(fam) for x in self.above_of(f, down0)}
            d["count"] = len(fam - gone)
            self.dtypes |= fam - gone
            cls -= fam
        sub = {(a, b) for a, b in F["sub_class"] | broader | included if a in cls and b in cls and a != b}
        # an individual of C that is itself a class (DPV's and Brick's two styles) is a kind of C
        typed = {(i, c) for c, i in F["member"] if i in cls and c in cls and i != c}
        up = collections.defaultdict(set)
        for a, b in sub:
            up[a].add(b)
        for i, c in sorted(typed):
            if c not in self.above_of(i, up):
                sub.add((i, c))
                up[i].add(c)
        self.cls, self.sub = cls, sub
        self.ind = {i for c, i in F["member"] if i not in cls and i not in self.props and i not in gone
                    and i not in self.dtypes and c in cls}
        self.member = {(c, i) for c, i in F["member"] if i in self.ind and c in cls}
        self.gone = gone

    @staticmethod
    def above_of(x, up):
        seen, todo = set(), [x]
        while todo:
            for p in up.get(todo.pop(), ()):
                if p not in seen:
                    seen.add(p)
                    todo.append(p)
        return seen

    # ── one name, one meaning ──
    def name_all(self):
        N = self.names
        for k in list(N["rename"]) + list(N["drop"]) + list(N.get("values", {})) + [c.get("family") for c in N["conventions"] if c.get("family")]:
            if k not in self.iri:
                self.problems.append(f"names.yaml names a term ontology2 does not have: {k}")
        down = collections.defaultdict(set)
        for a, b in self.sub:
            down[b].add(a)
        suffix = {}
        for c in N["conventions"]:
            if c.get("prefix"):
                fam = {a for a in self.ind | self.cls if a.startswith(c["prefix"])}
            elif c.get("below"):
                fam = self.above_of(c["family"], down)
            else:
                fam = {i for k, i in self.F["member"] if k == c["family"]}
            c["count"] = len(fam)
            for a in fam:
                suffix[a] = (c["suffix"], tuple(c.get("unless", ())))
        self.name = {}
        values = N.get("values", {})
        for a in self.cls | self.ind | self.props | self.dtypes:
            if a in N["rename"]:
                n = N["rename"][a]
            elif a in values:
                n = values[a]["name"]
            else:
                n = snake(re.split(r"[#/]", self.iri[a].rstrip("#/"))[-1])
                s, unless = suffix.get(a, ("", ()))
                if s and not n.endswith((s,) + unless):
                    n += s
            self.name[a] = n
        for prop in N.get("aliases", []):   # a term stated an alias of another takes its name
            for q, a, b in self.F["holds"]:
                if q == prop and a in self.name and b in self.name:
                    self.name[a] = self.name[b]
        for a, v in values.items():  # a class of one vocabulary that is a value here
            self.cls.discard(a)
            self.ind.add(a)
            self.member.add((v["of"], a))
            self.sub = {(x, y) for x, y in self.sub if a not in (x, y)}
        kind = collections.defaultdict(set)
        for a in self.cls: kind[self.name[a]].add("class")
        for a in self.ind: kind[self.name[a]].add("value")
        for a in self.props: kind[self.name[a]].add("property")
        for a in self.dtypes: kind[self.name[a]].add("datatype")
        # a property that shares its name with a class, a value or a datatype is has_<name>
        self.has = set()
        taken = {n for n, v in kind.items() if "property" in v and len(v) > 1}
        for a in self.props:
            if self.name[a] in taken:
                kind[self.name[a]].discard("property")
                self.name[a] = "has_" + self.name[a]
                self.has.add(self.name[a])
                kind[self.name[a]].add("property")
        self.kind = kind
        self.atoms = collections.defaultdict(set)
        for a, n in self.name.items():
            self.atoms[n].add(a)

    # ── one tree ──
    def tree(self):
        U = self.upper
        top = U["top"]
        usub = {(self.name[a], self.name[b]) for a, b in self.sub if self.name[a] != self.name[b]}
        classes = {self.name[a] for a in self.cls}
        for c, d in U["upper"].items():
            classes.add(c)
            if d.get("under"):
                usub.add((c, d["under"]))
        for c, p in U["attach"].items():
            if c not in classes:
                self.problems.append(f"upper.yaml attaches a class that is not there: {c}")
            for q in ([p] if isinstance(p, str) else p):
                if q not in classes:
                    self.problems.append(f"upper.yaml attaches {c} under a class that is not there: {q}")
                usub.add((c, q))
        for c, p in U.get("detach", {}).items():
            for q in ([p] if isinstance(p, str) else p):
                if (c, q) not in usub:
                    self.problems.append(f"upper.yaml detaches a link that is not there: {c} under {q}")
                usub.discard((c, q))
        usub = {(a, b) for a, b in usub if a != top}
        other = {a for a, b in usub if b != top}
        usub = {(a, b) for a, b in usub if b != top or a not in other}   # under the top only when under nothing else
        self.classes, self.usub = classes, usub
        self.up, self.down = collections.defaultdict(set), collections.defaultdict(set)
        for a, b in usub:
            self.up[a].add(b)
            self.down[b].add(a)
        self.roots = sorted(c for c in classes if not self.up[c] and c != top)
        self.above = {c: self.above_of(c, self.up) for c in classes}
        self.circles = sorted(c for c in classes if c in self.above[c])
        self.disjoint = [tuple(p) for p in U.get("disjoint", [])]
        self.unsat = collections.defaultdict(list)
        for c in sorted(classes):
            anc = self.above[c] | {c}
            for a, b in self.disjoint:
                if a in anc and b in anc:
                    self.unsat[(a, b)].append(c)

    def below(self, c):
        return self.above_of(c, self.down)

    # ── one module each ──
    def place(self):
        M = self.modules
        home = {}
        for mod, d in M["modules"].items():
            for c in d.get("roots", []):
                if c not in self.classes:
                    self.problems.append(f"modules.yaml: {mod} names a class that is not there: {c}")
                if c in home:
                    self.problems.append(f"modules.yaml: {c} is in {home[c]} and in {mod}")
                home[c] = mod
        self.module, self.torn = {}, {}
        for c in self.classes:
            level, seen, found = {c}, {c}, set()
            while level and not found:
                found = {home[x] for x in level if x in home}
                level = {p for x in level for p in self.up[x]} - seen
                seen |= level
            if len(found) == 1:
                self.module[c] = next(iter(found))
            elif found:
                order = list(M["modules"])
                self.module[c] = min(found, key=order.index)
                self.torn[c] = sorted(found, key=order.index)
        F = self.F
        doms = collections.defaultdict(set)
        for rel in ("domain", "domain_includes", "domain_union"):
            for p, c in F[rel]:
                if p in self.props and c in self.cls:
                    doms[self.name[p]].add(self.name[c])
        self.pmodule, self.spread, self.by_fallback = {}, {}, 0
        order = list(M["modules"])
        owner = lambda a: a.split("_")[0]
        for p in {self.name[a] for a in self.props}:
            on = [c for c in doms[p] if c in self.module]
            mods = {self.module[c] for c in on}
            if len(mods) == 1:
                self.pmodule[p] = next(iter(mods))
            elif mods:   # the nearest class above them all
                common = set.intersection(*[self.above[c] | {c} for c in on])
                low = [c for c in common if not (self.down[c] & common)]
                self.pmodule[p] = min((self.module[c] for c in low if c in self.module), key=order.index, default=M["several_domains"])
                self.spread[p] = sorted(mods)
            else:
                fb = {M["fallback"].get(owner(a)) for a in self.atoms[p] if a in self.props}
                self.pmodule[p] = next(iter(fb)) if len(fb) == 1 and None not in fb else M["no_domain"]
                self.by_fallback += 1
        self.vmodule = {}
        cand = collections.defaultdict(set)
        for c, i in self.member:
            cm = self.module.get(self.name[c] if c in self.name else c)
            if cm:
                cand[self.name[i]].add(cm)
        for a in self.ind:   # a value is in the module of its class; of several, the first listed
            n = self.name[a]
            fb = M["fallback"].get(owner(a))
            self.vmodule[n] = min(cand[n], key=order.index) if cand[n] else self.vmodule.get(n) or fb or M["no_domain"]

    # ── the report ──
    def report(self):
        out = []
        w = out.append
        k = self.kind
        n_cls = sum(1 for v in k.values() if "class" in v)
        w("# ontology3, step 1: the plan applied to ontology2\n")
        w("Written by `tools/plan.py --write`. Nothing is merged yet: this says what the decisions in `names.yaml`, "
          "`upper.yaml` and `modules.yaml` would give.\n")
        w("## Size\n")
        w(f"- terms of ontology2 that are kept: {len(self.name)} (of {len(self.iri)}); left out: "
          f"{len(self.deprecated & set(self.iri))} deprecated, {len(set(self.iri) - self.ours)} of vocabularies not encoded, "
          f"{len(self.dropped)} by decision")
        w(f"- united names: {len(k)}: {n_cls} classes, {sum(1 for v in k.values() if 'property' in v)} properties, "
          f"{sum(1 for v in k.values() if 'value' in v)} values, {sum(1 for v in k.values() if 'datatype' in v)} datatypes")
        shared = {n: a for n, a in self.atoms.items() if len({x.split('_')[0] for x in a}) > 1}
        w(f"- names that several vocabularies share, now one term: {len(shared)}")
        w(f"- properties renamed `has_<name>` because a class, a value or a datatype has the name: {len(self.has)}\n")
        w("## Decisions that do not fit ontology2\n")
        w("\n".join(f"- {p}" for p in self.problems) or "None.")
        w("\n## Naming conventions\n")
        for c in self.names["conventions"]:
            w(f"- `{c.get('family') or c.get('prefix') + '…'}` → `…{c['suffix']}`: {c['count']} terms. {c['why']}")
        two = {n: v for n, v in k.items() if len(v) > 1}
        w(f"\n## Names that are still two kinds of thing: {len(two)}\n")
        for n in sorted(two):
            w(f"- `{n}`: " + "; ".join(f"{a} ({self.what(a)})" for a in sorted(self.atoms[n])))
        w(f"\n## The tree\n")
        w(f"- classes with no parent, besides `{self.upper['top']}`: {len(self.roots)}")
        if self.roots:
            for r in sorted(self.roots, key=lambda r: -len(self.below(r))):
                w(f"  - `{r}` ({len(self.below(r))} below): {', '.join(sorted(self.atoms[r]))}")
        w(f"- classes in a circle: {len(self.circles)}" + (": " + ", ".join(self.circles[:40]) if self.circles else ""))
        w("\n### The upper classes\n")
        w("| class | under | below it | what it is |\n|---|---|---:|---|")
        for c, d in self.upper["upper"].items():
            w(f"| `{c}` | {d.get('under') or ''} | {len(self.below(c))} | {d['says']} |")
        ups = [c for c, d in self.upper["upper"].items() if d.get("under") == self.upper["top"] and not d.get("aspect")]
        w("\n### Classes under two upper classes\n")
        w("Every pair of upper classes, and the classes that stand under both. A pair with none can be stated "
          "disjoint as the tree stands; a pair with some needs a decision first.\n")
        w("| pair | under both | stated disjoint | for example |\n|---|---:|---|---|")
        sets = {c: self.below(c) | {c} for c in ups}
        for i, a in enumerate(ups):
            for b in ups[i + 1:]:
                both = sorted(sets[a] & sets[b])
                st = "yes" if (a, b) in self.disjoint or (b, a) in self.disjoint else ""
                if both or st:
                    tops = [c for c in both if not (self.up[c] & set(both))]
                    w(f"| {a}, {b} | {len(both)} | {st} | {', '.join(tops[:8])} |")
        w(f"\n### Disjointness stated in `upper.yaml`: {len(self.disjoint)} pairs; classes they make impossible: "
          f"{sum(len(v) for v in self.unsat.values())}\n")
        for (a, b), cs in self.unsat.items():
            tops = [c for c in cs if not (self.up[c] & set(cs))]
            w(f"- {a} | {b}: {len(cs)} classes, from {', '.join(tops[:12])}")
        w("\n## Modules\n")
        w("| module | classes | properties | values | what it holds |\n|---|---:|---:|---:|---|")
        cm = collections.Counter(self.module.values())
        pm = collections.Counter(self.pmodule.values())
        vm = collections.Counter(self.vmodule.values())
        for mod, d in self.modules["modules"].items():
            w(f"| `{mod}` | {cm[mod]} | {pm[mod]} | {vm[mod]} | {d['holds']} |")
        none = sorted(c for c in self.classes if c not in self.module)
        w(f"\n- classes with no module: {len(none)}" + (": " + ", ".join(none[:60]) if none else ""))
        w(f"- classes whose nearest module roots disagree (the first in the list above takes them): {len(self.torn)}")
        for pair, n in collections.Counter(" + ".join(v) for v in self.torn.values()).most_common(12):
            ex = [c for c, v in sorted(self.torn.items()) if " + ".join(v) == pair][:6]
            w(f"  - {pair}: {n} ({', '.join(ex)})")
        w(f"- properties used on classes of several modules (in the module of the nearest class above them all): {len(self.spread)}")
        w(f"- properties that name no class they apply to (placed by their vocabulary's subject): {self.by_fallback}")
        return "\n".join(out) + "\n"

    def what(self, a):
        return "class" if a in self.cls else "value" if a in self.ind else "property" if a in self.props else "datatype"


def main():
    p = Plan()
    text = p.report()
    if "--list" in sys.argv:
        what = sys.argv[sys.argv.index("--list") + 1]
        if what == "roots":
            for r in sorted(p.roots, key=lambda r: -len(p.below(r))):
                print(f"{len(p.below(r)):5} {r:36} {','.join(sorted(p.atoms[r]))[:60]:60} {' '.join(sorted(p.down[r], key=lambda c: -len(p.below(c)))[:8])}")
        elif what == "module":
            mod = sys.argv[sys.argv.index("--list") + 2]
            print(" ".join(sorted(c for c, m in p.module.items() if m == mod)))
        elif what == "torn":
            for c, v in sorted(p.torn.items()):
                print(c, v, sorted(p.up[c]))
        elif what == "kids":
            for c in sys.argv[sys.argv.index("--list") + 2:]:
                print(f"-- {c} [{p.module.get(c)}] under {sorted(p.up[c])}: " + ", ".join(f"{k}({len(p.below(k))})" for k in sorted(p.down[c], key=lambda k: -len(p.below(k)))))
        elif what == "overlap":
            a, b = sys.argv[sys.argv.index("--list") + 2:][:2]
            both = sorted((p.below(a) | {a}) & (p.below(b) | {b}))
            for c in both:
                if not (p.up[c] & set(both)):
                    print(f"{c} ({len(p.below(c) & set(both))} below) under {sorted(p.up[c])}: {sorted(p.atoms[c])}")
        elif what == "shared":   # names that atoms of the given vocabulary share with another's
            v = sys.argv[sys.argv.index("--list") + 2]
            for n, atoms in sorted(p.atoms.items()):
                own = {a.split("_")[0] for a in atoms}
                if v in own and len(own) > 1:
                    print(f"{n} [{'/'.join(sorted(p.kind[n]))}] {sorted(atoms)} under {sorted(p.up.get(n, []))}")
        elif what == "spread":
            for q, v in sorted(p.spread.items()):
                print(q, p.pmodule[q], v)
        return 0
    if "--write" in sys.argv:
        open(os.path.join(O3, "plan", "REPORT.md"), "w").write(text)
    else:
        print(text)
    return 1 if p.problems else 0


if __name__ == "__main__":
    sys.exit(main())
