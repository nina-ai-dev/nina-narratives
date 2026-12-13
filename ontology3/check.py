#!/usr/bin/env python3
"""ontology3's consistency: one vocabulary, in modules by domain, with no statements that cannot all hold.

  1. declarations: every term is declared once, in one module, as one type; every statement names declared terms of
     the type its place asks; each module's `% needs:` is the modules whose terms it names; the instances
     (terms.llp, world.llp, each sim/) are current (tools/terms.py)
  2. it compiles (metisc): the logic member alone is abstract and nothing else (four types an instance completes);
     the fixture, each module alone and all together compile, and metisc's lint finds nothing in them; and the
     compiler refuses a statement that names a term
     its instance does not hold
  3. the rules read alike: on the fixture, metispy's tabled SLD solver, metisc's grounding and the least model
     (model.py) give every derived relation the same members; every flaw fires there, and a circle is caught
  4. no flaw: in the least model of each module alone and of all together, no flaw relation has a member. Nothing
     is accepted: a flaw fails the check. And the check can see: with one wrong statement added
     to a real module, its flaw is raised
  5. size

    ontology3/check.py            exit 1 on any of the above
    ontology3/check.py --flaws    also list every flaw found, by module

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
METISPY = os.environ.get("METISPY") or os.path.join(HERE, "..", "..", "metispy")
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

        print("== 1. declarations: each term once, every statement of declared terms of the right type, the instances current")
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

        print("== 2. it compiles (metisc): the fixture, each module alone, all together")
        cases = [("fixture", "fixture/world.llp")] + [(m, f"{m}/sim/world.llp") for m in mods] + [("all", "world.llp")]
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

        print("== 4. no flaw, in each module alone and in all together (the least model)")
        found = collections.defaultdict(set)
        for m in mods + ["all"]:
            if m == "all":
                lm = model.load(root, mods)
            else:   # the module alone: its statements, and the declarations of the others' terms it names
                facts = model.facts_of(os.path.join(root, m, "facts.llp"))
                for rel, rows in model.facts_of(os.path.join(root, m, "sim", "named.llp")).items():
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
        probe_in = next((m for m in mods if len(model.facts_of(os.path.join(root, m, "facts.llp")).get("disjoint", ())) > 2
                         and model.facts_of(os.path.join(root, m, "facts.llp")).get("value")), None)
        if probe_in:
            base = model.facts_of(os.path.join(root, probe_in, "facts.llp"))
            for rel, rows in model.facts_of(os.path.join(root, probe_in, "sim", "named.llp")).items():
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
            for m in mods + ["all"]:
                for n, row in sorted(found[m]):
                    print(f"  {m}\t{n}({', '.join(row)})")
        bad |= any(found.values())

        print("== 5. size")
        nfacts = 0
        for m in mods:
            f = model.facts_of(os.path.join(root, m, "facts.llp"))
            n = sum(len(rows) for rows in f.values())
            nfacts += n
            print(f"  {m:14} " + "  ".join(f"{len(f.get(t, ())):5} {t}" for t in terms.TYPES) + f"  {n:6} statements")
        print(f"  {len(declared)} terms, {nfacts} statements; the least model of all: " +
              ", ".join(f"{n} {len(whole.rows(n))}" for n in DERIVED))
        print("NOT CONSISTENT" if bad else "CONSISTENT: one vocabulary, no flaw")
        return 1 if bad else 0
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
