#!/usr/bin/env python3
"""The united vocabulary's consistency: one vocabulary, in modules by domain, with no statements that cannot all hold.

  1. declarations and layers: every term is declared once, in one module, as one type; every statement names
     declared terms of the type its place asks; no statement names a term of a group above its module's (the file
     `layers`), and each group's classes, with those below, all stand under `thing`; each module's `% needs:` is the
     modules whose terms it names; the instances (terms.llp, world.llp, each group's, each sim/) are current
     (tools/terms.py)
  2. it compiles (metisc): the logic member alone is abstract and nothing else (four types an instance completes);
     the fixture, each module alone, each group with those below and all together compile, and metisc's lint finds
     nothing in them; and the compiler refuses a statement that names a term its instance does not hold
  3. the rules read alike: on the fixture, metispy's tabled SLD solver, metisc's grounding and the least model
     (model.py) give every derived relation the same members; every flaw fires there, and a circle is caught
  4. no flaw: in the least model of each module alone, of each group with those below and of all together, no flaw
     relation has a member. Nothing is accepted: a flaw fails the check. And the check can see: with one wrong
     statement added to a real module, its flaw is raised
  5. the cuts (tools/cut.py): each cut's derived files are current; it compiles, with no lint finding and no flaw; and
     among its classes its own least model says of "under" and of "never both" exactly what the whole's says
  6. size

    ontology/vocabulary.py            exit 1 on any of the above
    ontology/vocabulary.py --flaws    also list every flaw found, by module

METISC: the compiler; METISPY: a metispy checkout (default: a sibling of this repository). The flaws of the whole
are read in the least model, not by grounding: the grounder enumerates each variable over its type.
"""
import collections, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import model  # noqa: E402
import terms  # noqa: E402

METISC = os.environ.get("METISC") or "metisc"
METISPY = os.environ.get("METISPY") or next((p for p in (os.path.join(HERE, "..", "..", "metispy"),   # a sibling
                                                          os.path.join(HERE, "..", "..", "perotheia-packages", "metispy"))
                                             if os.path.isdir(p)), os.path.join(HERE, "..", "..", "metispy"))
DERIVED = ["up", "above", "prop_above", "entails", "typed", "instance"]
BAD_ROWS = {   # one more statement on the fixture, and the flaw it must raise
    "flaw_circle": "sub_class(c, a).",
}


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    return r.stdout + r.stderr


def errors(path):
    out = sh(METISC, "--diagnostics", path)
    return [l for l in out.splitlines() if l.startswith(("error", "Fatal"))]


def fixture_check(root, sig, flaws):
    fx = os.path.join(root, "fixture")
    rules = model.rules_of(os.path.join(root, "logic", "logic.llp"))
    least = model.Model(rules, model.facts_of(os.path.join(fx, "facts.llp")))
    problems = []
    sys.path.insert(0, METISPY)
    try:
        from metis.lang.compiler import load_llp
    except ImportError as e:
        return [f"metispy not found ({METISPY}): {e}"], {}
    db = load_llp(os.path.join(fx, "world.llp")).catalog.horn_db()
    for n in DERIVED + flaws:
        vs = [f"?V{i}" for i in range(len(sig[n]))]
        sld = {tuple(sol[v[1:]] for v in vs) for sol in db.solutions([(n, tuple(vs))])}
        if sld != least.rows(n):
            problems.append(f"{n}: SLD {sorted(sld - least.rows(n))[:3]} not in the least model, "
                            f"{sorted(least.rows(n) - sld)[:3]} not in SLD")
    probe = os.path.join(fx, "probe.llp")
    text = open(os.path.join(fx, "world.llp")).read().replace("catalog o3_fixture_sim 1.", "catalog o3_fixture_probe 1.")
    text += "namespace audit produce (dyn).\npred probe : audit.\n"
    text += "".join(f"pred got_{n}({', '.join(sig[n])}) : audit.\n" for n in flaws)
    text += "stage act {\n" + "".join(
        f"  %% .\n  list_{n} [dyn] : $probe * {n}({vs}) -o got_{n}({vs}).\n"
        for n in flaws for vs in [", ".join(f"V{i}" for i in range(len(sig[n])))]) + "}\n"
    open(probe, "w").write(text)
    wire = sh(METISC, "--wire", probe)
    os.remove(probe)
    for n in flaws:
        ground = {tuple(a.split(",")) for m, a in re.findall(r"o got_(\w+)\(([^)]*)\) 1", wire) if m == n}
        if ground != least.rows(n):
            problems.append(f"{n}: metisc grounds {sorted(ground)[:3]}, the least model has {sorted(least.rows(n))[:3]}")
        if not least.rows(n) and n not in BAD_ROWS:
            problems.append(f"{n}: does not fire on the fixture")
    for n, row in BAD_ROWS.items():
        facts = model.facts_of(os.path.join(fx, "facts.llp"))
        rel, a = re.match(r"(\w+)\(([^)]*)\)\.", row).groups()
        facts[rel].add(model.args(a))
        if not model.Model(rules, facts).rows(n):
            problems.append(f"{n}: not raised by {row}")
    return problems, {n: sorted(least.rows(n)) for n in flaws}


def main():
    tmp = tempfile.mkdtemp()
    root = os.path.join(tmp, "o3")
    shutil.copytree(HERE, root, ignore=shutil.ignore_patterns("__pycache__", "tools"))
    bad = False
    try:
        sig = terms.signatures(root)
        flaws = [n for n in sig if n.startswith("flaw_")]
        mods = terms.modules(root)
        at, layer = terms.where(root)
        gs = terms.groups(root)
        cuts = [(g, [m for m in mods if layer[m] <= i]) for i, (g, _) in enumerate(gs[:-1])]   # a group with those below

        print("== 1. declarations and layers: each term once, every statement of declared terms of the right type and of no higher group")
        out, problems, declared = terms.files(root)
        stale = [k for k, v in out.items() if not os.path.exists(os.path.join(root, k)) or open(os.path.join(root, k)).read() != v]
        for p in problems[:20]:
            print("  BAD " + p)
        if stale:
            print("  STALE (run tools/terms.py): " + " ".join(stale[:6]))
        c = collections.Counter(t for t, _ in declared.values())
        print(f"  {'ok ' if not problems and not stale else 'BAD'} {len(declared)} terms in {len(mods)} modules: " +
              ", ".join(f"{c[t]} {t}" for t in terms.TYPES))
        bad |= bool(problems or stale)
        # a group stands with only those below it: no statement points upward (above), and its tree is whole
        for i, (g, ms) in enumerate(gs):
            cut = [m for m in mods if layer[m] <= i]
            par = collections.defaultdict(set)
            classes = set()
            for m in cut:
                f = model.facts_of(os.path.join(root, at[m], "facts.llp"))
                classes |= {c for (c,) in f.get("class", ())}
                for rel in ("sub_class", "iff_all"):
                    for c, d in f.get(rel, ()):
                        par[c].add(d)
                for c, d in f.get("union_of", ()):
                    par[d].add(c)
            rooted, todo = {"thing"}, ["thing"]
            kids = collections.defaultdict(set)
            for c, ds in par.items():
                for d in ds:
                    kids[d].add(c)
            while todo:
                for c in kids[todo.pop()]:
                    if c not in rooted:
                        rooted.add(c)
                        todo.append(c)
            loose = sorted(classes - rooted)
            print(f"  {'ok ' if not loose else 'BAD'} {g}: {' '.join(ms)}; with those below, {len(classes)} classes, each under `thing`" +
                  (f" but {len(loose)}: {' '.join(loose[:6])}" if loose else ""))
            bad |= bool(loose)

        print("== 2. it compiles (metisc): the fixture, each module alone, each group with those below, all together")
        cases = ([("fixture", "fixture/world.llp")] + [(m, f"{at[m]}/sim/world.llp") for m in mods] +
                 [(g, f"{g}/world.llp") for g, _ in cuts] + [("all", "world.llp")])
        failed = []
        alone = os.path.join(root, "logic_alone.llp")   # the logic with no instance: abstract, and nothing else wrong
        open(alone, "w").write('catalog o3_logic_alone 1.\nlayers (dyn).\nstages (act).\ninclude "logic/logic.llp".\n')
        err = [e for e in errors(alone) if not e.startswith("error type-incomplete")]
        abstract = sum(e.startswith("error type-incomplete") for e in errors(alone))
        os.remove(alone)
        print(f"  {'ok ' if not err and abstract == 4 else 'BAD'} the logic alone is abstract: {abstract} types an instance completes" +
              (": " + err[0][:120] if err else ""))
        bad |= bool(err) or abstract != 4
        for name, path in cases:
            err = errors(os.path.join(root, path))
            if err:
                failed.append(name)
                print(f"  BAD {name}: {err[0][:150]}")
        print(f"  {'ok ' if not failed else 'BAD'} {len(cases) - len(failed)} of {len(cases)} compile")
        linted = []   # metisc's lint (shape findings over a compiled program), strict
        for name, path in cases:
            out = sh(METISC, "--lint", os.path.join(root, path), "--strict").strip()
            if not out.endswith("no lint finding"):
                linted.append(name)
                print(f"  BAD lint {name}: {out.splitlines()[0][:150] if out else 'no answer'}")
        print(f"  {'ok ' if not linted else 'BAD'} {len(cases) - len(linted)} of {len(cases)} with no lint finding")
        bad |= bool(linted)
        wrong = os.path.join(root, "fixture", "wrong.llp")
        open(wrong, "w").write(open(os.path.join(root, "fixture", "world.llp")).read() + "sub_class(a, nobody).\n")
        refused = bool(errors(wrong)) or "nobody" in sh(METISC, "--diagnostics", wrong)
        os.remove(wrong)
        print(f"  {'ok ' if refused else 'BAD'} a statement naming a term the instance does not hold is refused")
        bad |= bool(failed) or not refused

        print("== 3. the rules read alike: metispy's SLD, metisc's grounding, the least model (fixture/)")
        problems, fired = fixture_check(root, sig, flaws)
        for p in problems:
            print("  DIFFER " + p)
        for n, rows in fired.items():
            print(f"  fires  {n}{rows[0] if rows else ' (by a circle added: ' + BAD_ROWS.get(n, '') + ')'}")
        if not problems:
            print(f"  agree  on {len(DERIVED + flaws)} derived relations")
        bad |= bool(problems)

        print("== 4. no flaw, in each module alone, in each group with those below, and in all together (the least model)")
        found = collections.defaultdict(set)
        cut_of = dict(cuts)
        for m in mods + [g for g, _ in cuts] + ["all"]:
            if m == "all":
                lm = model.load(root, [at[x] for x in mods])
            elif m in cut_of:
                lm = model.load(root, [at[x] for x in cut_of[m]])
            else:   # the module alone: its statements, and the declarations of the others' terms it names
                facts = model.facts_of(os.path.join(root, at[m], "facts.llp"))
                for rel, rows in model.facts_of(os.path.join(root, at[m], "sim", "named.llp")).items():
                    facts[rel] |= rows
                lm = model.Model(model.rules_of(os.path.join(root, "logic", "logic.llp")), facts)
            for n in flaws:
                for row in lm.rows(n):
                    found[m].add((n, row))
            counts = ", ".join(f"{n} {sum(1 for f, _ in found[m] if f == n)}" for n in flaws if any(f == n for f, _ in found[m]))
            print(f"  {'ok ' if not found[m] else 'BAD'} {m:14} {counts or 'none'}")
            if m == "all":
                whole = lm
        # the check can see: one wrong statement added to a real module, and its flaw is raised
        rules = model.rules_of(os.path.join(root, "logic", "logic.llp"))
        probe_in = next((m for m in sorted(mods) if len(model.facts_of(os.path.join(root, at[m], "facts.llp")).get("disjoint", ())) > 2
                         and model.facts_of(os.path.join(root, at[m], "facts.llp")).get("value")), None)
        if probe_in:
            base = model.facts_of(os.path.join(root, at[probe_in], "facts.llp"))
            for rel, rows in model.facts_of(os.path.join(root, at[probe_in], "sim", "named.llp")).items():
                base[rel] |= rows
            a, b = sorted(base["disjoint"])[0]
            v = sorted(base["value"])[0][0]
            q = sorted(base["property"])[0][0]
            for flaw, rows in (("flaw_unsatisfiable", [("sub_class", (a, b))]),
                               ("flaw_clash", [("member", (a, v)), ("member", (b, v))]),
                               ("flaw_domain", [("domain", (q, a)), ("domain", (q, b))])):
                facts = collections.defaultdict(set, {k: set(r) for k, r in base.items()})
                for rel, row in rows:
                    facts[rel].add(row)
                ok = bool(model.Model(rules, facts).rows(flaw))
                said = " ".join(f"{rel}({', '.join(row)})." for rel, row in rows)
                print(f"  {'caught' if ok else 'MISSED'} in {probe_in}, with {said[:90]} added: {flaw}")
                bad |= not ok
        if "--flaws" in sys.argv:
            for m in mods + [g for g, _ in cuts] + ["all"]:
                for n, row in sorted(found[m]):
                    print(f"  {m}\t{n}({', '.join(row)})")
        bad |= any(found.values())

        print("== 5. the cuts: what an image compiles says, among its classes, what the whole says")
        import cut as cutting
        cout, cproblems, creport = cutting.files(root)
        def there(k):   # a file a cut writes outside the vocabulary's own folders (`@tree`) is read where it really is
            return os.path.normpath(os.path.join(HERE if os.path.normpath(k).startswith("..") else root, k))
        cstale = [k for k, v in cout.items() if not os.path.exists(there(k)) or open(there(k)).read() != v]
        for p in cproblems:
            print("  BAD " + p)
        if cstale:
            print("  STALE (run tools/cut.py): " + " ".join(cstale))
        bad |= bool(cproblems or cstale)

        def never_both(lm, among):   # pairs that lie under classes stated disjoint, read in a least model
            over = collections.defaultdict(set)
            for c, d in lm.rows("above"):
                if c in among:
                    over[c].add(d)
            dis = lm.rows("disjoint")
            return {(a, b) for a in among for b in among if a < b
                    and any((x, y) in dis or (y, x) in dis for x in over[a] for y in over[b])}

        for name, r in creport.items():
            path = os.path.join(root, "cuts", name, "world.llp")
            err = errors(path)
            lint = sh(METISC, "--lint", path, "--strict").strip()
            lm = model.Model(rules, model.facts_of(os.path.join(root, "cuts", name, "facts.llp")))
            fl = [(n, row) for n in flaws for row in lm.rows(n)]
            k = r["cut"]
            under_cut = {(c, d) for c, d in lm.rows("above") if c in k and d in k}   # its free names are no class of the whole
            under_all = {(c, d) for c, d in whole.rows("above") if c in k and d in k}
            never_cut, never_all = never_both(lm, k), never_both(whole, k)
            ok = not err and lint.endswith("no lint finding") and not fl and under_cut == under_all and never_cut == never_all
            print(f"  {'ok ' if ok else 'BAD'} {name}: {len(k)} classes; it compiles, no lint finding, no flaw; under ({len(under_cut)} pairs) and "
                  f"never both ({len(never_cut)}) as the whole says; {r['others']} other classes reduce to it, "
                  f"{len(r['only_top'])} only to `thing`")
            many = sorted(c for c, v in r["serving"].items() if len(v) > 1)
            stated = {(c, d) for p, c, d in whole.rows("kinds_hold") if p == "serves"}
            over = collections.defaultdict(set)
            for c, d in whole.rows("above"):
                over[c].add(d)
            unstated = sorted((c, d) for c, v in r["serving"].items() for d in v if not any((a, d) in stated for a in over[c]))
            print(f"  {'ok ' if not unstated else 'BAD'} {name}: {len(r['serving'])} other classes serve one of its classes, each by a kind above it "
                  f"that is stated to (the whole's own `above`); {len(many)} serve more than one{': ' + ' '.join(many[:6]) if many else ''}; "
                  f"served classes outside the cut: {' '.join(r['serves_out']) or 'none'}")
            bad |= bool(unstated)
            if not ok:
                print(f"      compile {err[:1]}, lint {lint[:80]!r}, flaws {fl[:2]}, under differs {sorted(under_cut ^ under_all)[:4]}, "
                      f"never differs {sorted(never_cut ^ never_all)[:4]}")
            bad |= not ok

        print("== 6. size")
        nfacts = 0
        for m in mods:
            f = model.facts_of(os.path.join(root, at[m], "facts.llp"))
            n = sum(len(rows) for rows in f.values())
            nfacts += n
            print(f"  {at[m]:22} " + "  ".join(f"{len(f.get(t, ())):5} {t}" for t in terms.TYPES) + f"  {n:6} statements")
        print(f"  {len(declared)} terms, {nfacts} statements; the least model of all: " +
              ", ".join(f"{n} {len(whole.rows(n))}" for n in DERIVED))
        print("NOT CONSISTENT" if bad else "CONSISTENT: one vocabulary, no flaw")
        return 1 if bad else 0
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
