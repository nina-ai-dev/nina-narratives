#!/usr/bin/env python3
"""ontology2's consistency: the published vocabularies, each alone and all together, as the rdf member reads them.

  1. each member compiles alone (rdf + every term + its own facts), and all of them together (metisc)
  2. the rules read alike by both readings: on a fixture without circles (fixture/), metispy's tabled SLD solver and
     the least model (model.py) give every derived relation the same members, and metisc's grounding of the flaws
     agrees; every flaw fires there
  3. statements that cannot all hold (an unsatisfiable class, an individual of two disjoint classes, a property of
     both sorts, …), each member alone and all together, in the least model: findings, listed and compared with
     FINDINGS.golden, never hidden by changing the facts. A bad row for each, in a real vocabulary, fires
  4. what is odd but legal (a subclass circle, a pun) and what is dangling (named and declared by no member):
     dangling branches are allowed (the vocabularies name others ontology2 does not encode); a term of an encoded
     vocabulary's own namespace that no statement declares is listed apart, as a finding
  5. size

    ontology2/check.py                 all of the above; exit 1 on a compile error, a disagreement, a flaw that does
                                       not fire, or findings that differ from FINDINGS.golden
    ontology2/check.py --update        write FINDINGS.golden from this run (a person reads the diff before committing)

METISC: the compiler; METISPY: a metispy checkout (default: a sibling of this repository). Grounding the probes with
metisc is done on the fixture only: its grounder enumerates each variable over its type, 9,199 terms here.
Nothing here reads ontology/ (the first ontology): ontology2 is kept apart on purpose.
"""
import collections, os, re, shutil, subprocess, sys, tempfile

import yaml

import model

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = yaml.safe_load(open(os.path.join(HERE, "sources.yaml")))
MEMBERS = list(SOURCES)
METISC = os.environ.get("METISC") or "metisc"
METISPY = os.environ.get("METISPY") or os.path.join(HERE, "..", "..", "metispy")
DERIVED = ["up", "above", "prop_up", "prop_above", "entails", "typed", "instance"]
FLAWS = ["flaw_unsatisfiable", "flaw_clash", "flaw_sorts", "flaw_asymmetric", "flaw_irreflexive", "flaw_property_disjoint"]
ODD = ["circular", "pun"]
HEAD = "catalog o2_check 1.\nlayers (dyn).\nstages (act).\n"


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    return r.stdout + r.stderr


def arity(root, rel):
    m = re.search(rf"^bwd {rel}\(([^)]*)\)", open(os.path.join(root, "rdf", "rdf.llp")).read(), re.M)
    return [x.strip() for x in m.group(1).split(",")]


def program(root, members, probes=()):
    text = HEAD + 'include "terms.llp".\ninclude "rdf/rdf.llp".\ninclude "rdf/facts.llp".\n'
    text += "".join(f'include "{m}/{m}.llp".\ninclude "{m}/facts.llp".\n' for m in members)
    if probes:
        text += "namespace audit produce (dyn).\npred probe : audit.\n"
        for n in probes:
            text += f"pred got_{n}({', '.join(arity(root, n))}) : audit.\n"
        text += "stage act {\n"
        for n in probes:
            vs = ", ".join(f"V{i}" for i in range(len(arity(root, n))))
            text += f"  %% .\n  list_{n} [dyn] : $probe * {n}({vs}) -o got_{n}({vs}).\n"
        text += "}\n"
    return text


def run(root, members, probes=()):
    """→ the compiler's errors, the members of each probed relation, the ground events."""
    p = os.path.join(root, "check_case.llp")
    open(p, "w").write(program(root, members, probes))
    err = [l for l in sh(METISC, "--diagnostics", p).splitlines() if l.startswith("error")]
    wire = sh(METISC, "--wire", p) if not err else ""
    os.remove(p)
    got = {n: set() for n in probes}
    for n, args in re.findall(r"o got_(\w+)\(([^)]*)\) 1", wire):
        got[n].add(tuple(args.split(",")))
    return err, got, sum(l.startswith("E ") for l in wire.splitlines())


def facts_of(root, m):
    rows = collections.defaultdict(list)
    for rel, args in re.findall(r"^(\w+)\(([^)]*)\)\.$", open(os.path.join(root, m, "facts.llp")).read(), re.M):
        rows[rel].append([a.strip() for a in args.split(",")])
    return rows


def names(root, m):
    out = {}
    for line in open(os.path.join(root, m, "names.tsv")).read().splitlines()[1:]:
        atom, iri, kind, _ = (line.split("\t") + ["", "", "", ""])[:4]
        out[atom] = (iri, kind)
    return out


def bad_rows(root):
    """One row (or a few) for each flaw, in some vocabulary's facts: with it the flaw must fire."""
    foaf = facts_of(root, "foaf")
    a, b = foaf["disjoint"][0]
    p = foaf["object_property"][0][0]
    q = foaf["object_property"][1][0]
    return {
        "flaw_unsatisfiable": ("foaf", f"sub_class({a}, {b})."),
        "flaw_clash": ("foaf", f"member({a}, {p}).\nmember({b}, {p})."),
        "flaw_sorts": ("foaf", f"datatype_property({p})."),
        "flaw_asymmetric": ("foaf", f"asymmetric({p}).\nholds({p}, {a}, {b}).\nholds({p}, {b}, {a})."),
        "flaw_irreflexive": ("foaf", f"irreflexive({p}).\nholds({p}, {a}, {a})."),
        "flaw_property_disjoint": ("foaf", f"property_disjoint({p}, {q}).\nholds({p}, {a}, {b}).\nholds({q}, {a}, {b})."),
    }


def dangling(root):
    """Terms some member names and no member declares (as a class, property, datatype or an individual of a class).
    → {member: (of its own namespace, of another encoded vocabulary, of a vocabulary not encoded)}."""
    declared = set()
    named = {}
    for m in MEMBERS:
        f = facts_of(root, m)
        for rel in ("class", "property", "datatype"):
            declared |= {r[0] for r in f[rel]}
        declared |= {r[1] for r in f["member"]} | {r[1] for r in f["one_of"]}
        named[m] = {a for rows in f.values() for r in rows for a in r if not re.match(r"^(exactly|min|max)_\d+$", a)}
    out = {}
    for m in MEMBERS:
        ns = names(root, m)
        own, other, outside = [], [], []
        for t in sorted(named[m] - declared):
            iri = ns.get(t, ("", ""))[0]
            owner = next((v for v, s in SOURCES.items() if any(iri.startswith(n) for n in s["ns"])), None)
            (own if owner == m else other if owner else outside).append(t)
        out[m] = (own, other, outside)
    return out


def fixture_check(root):
    """→ problems: where the two readings (and metisc's grounding of the flaws) differ on the fixture, or a flaw
    does not fire there."""
    fx = os.path.join(root, "fixture")
    rules = model.rules_of(os.path.join(root, "rdf", "rdf.llp"))
    least = model.Model(rules, model.facts_of(os.path.join(fx, "facts.llp")))
    problems = []
    sys.path.insert(0, METISPY)
    try:
        from metis.lang.compiler import load_llp
    except ImportError as e:
        return [f"metispy not found ({METISPY}): {e}"]
    db = load_llp(os.path.join(fx, "world.llp")).catalog.horn_db()
    for n in DERIVED + FLAWS + ODD:
        vs = [f"?V{i}" for i in range(len(arity(root, n)))]
        sld = {tuple(sol[v[1:]] for v in vs) for sol in db.solutions([(n, tuple(vs))])}
        if sld != least.rows(n):
            problems.append(f"{n}: SLD {sorted(sld - least.rows(n))[:3]} not in the least model, "
                            f"{sorted(least.rows(n) - sld)[:3]} not in SLD")
    probe = os.path.join(fx, "probe.llp")
    text = open(os.path.join(fx, "world.llp")).read().replace("catalog o2_fixture_sim 1.", "catalog o2_fixture_probe 1.")
    text += "namespace audit produce (dyn).\npred probe : audit.\n"
    text += "".join(f"pred got_{n}({', '.join(arity(root, n))}) : audit.\n" for n in FLAWS)
    text += "stage act {\n" + "".join(
        f"  %% .\n  list_{n} [dyn] : $probe * {n}({vs}) -o got_{n}({vs}).\n"
        for n in FLAWS for vs in [", ".join(f"V{i}" for i in range(len(arity(root, n))))]) + "}\n"
    open(probe, "w").write(text)
    wire = sh(METISC, "--wire", probe)
    os.remove(probe)
    for n in FLAWS:
        ground = {tuple(a.split(",")) for m, a in re.findall(r"o got_(\w+)\(([^)]*)\) 1", wire) if m == n}
        if ground != least.rows(n):
            problems.append(f"{n}: metisc grounds {sorted(ground)}, the least model has {sorted(least.rows(n))}")
        if not least.rows(n):
            problems.append(f"{n}: does not fire on the fixture")
    return problems, {n: sorted(least.rows(n)) for n in FLAWS}


def main():
    update = sys.argv[1:2] == ["--update"]
    tmp = tempfile.mkdtemp()
    root = os.path.join(tmp, "o2")
    shutil.copytree(HERE, root, ignore=shutil.ignore_patterns("__pycache__", "tools"))
    sys.path.insert(0, root)
    bad = False
    findings = []
    try:
        print("== 1. each member alone, then all together: compiles (metisc)")
        for m in ["rdf"] + MEMBERS:
            err, _, _ = run(root, [] if m == "rdf" else [m])
            print(f"  {'ok ' if not err else 'BAD'} {m}" + (": " + err[0][:140] if err else ""))
            bad |= bool(err)
        err, _, _ = run(root, MEMBERS)
        print(f"  {'ok ' if not err else 'BAD'} all {len(MEMBERS)} together" + (": " + err[0][:140] if err else ""))
        bad |= bool(err)

        print("== 2. the rules read alike: metispy's SLD, the least model, metisc's grounding (fixture/)")
        got = fixture_check(root)
        problems, fired = (got, {}) if isinstance(got, list) else got
        for p in problems:
            print("  DIFFER " + p)
        for n, rows in fired.items():
            print(f"  fires  {n}{rows[0] if rows else ''}")
        if not problems:
            print(f"  agree  on {len(DERIVED + FLAWS + ODD)} derived relations")
        bad |= bool(problems)

        print("== 3. statements that cannot all hold (the least model; findings, not hidden)")
        rules = model.rules_of(os.path.join(root, "rdf", "rdf.llp"))
        for m in MEMBERS + ["all"]:
            lm = model.load(root, MEMBERS if m == "all" else [m])
            for n in FLAWS + ODD:
                for row in sorted(lm.rows(n)):
                    findings.append(f"{m}\t{n}({','.join(row)})")
            counts = ", ".join(f"{n} {len(lm.rows(n))}" for n in FLAWS + ODD if lm.rows(n))
            print(f"  {m:7} {counts or 'none'}")
        for n, (m, row) in bad_rows(root).items():
            facts = model.facts_of(os.path.join(root, m, "facts.llp"))
            for line in row.splitlines():
                rel, a = re.match(r"(\w+)\(([^)]*)\)\.", line).groups()
                facts[rel].add(model.args(a))
            for p, rows in model.facts_of(os.path.join(root, "rdf", "facts.llp")).items():
                facts[p] |= rows
            lm = model.Model(rules, facts)
            ok = bool(lm.rows(n))
            print(f"  {'caught ' if ok else 'MISSED '} {row.replace(chr(10), ' ')[:70]:72} {n}{sorted(lm.rows(n))[0] if ok else ''}")
            bad |= not ok

        print("== 4. dangling (allowed: named here, declared by no member)")
        for m, (own, other, outside) in dangling(root).items():
            line = f"  {m:7} own {len(own):4}  other encoded {len(other):4}  not encoded {len(outside):4}"
            if own:
                line += "   own: " + " ".join(own[:5]) + (" …" if len(own) > 5 else "")
            print(line)
            findings += [f"{m}\tdangling_own({t})" for t in own]

        print("== 5. size")
        terms = len(re.findall(r"\w+", re.search(r"type term \{([^}]*)\}", open(os.path.join(root, "terms.llp")).read()).group(1)))
        nfacts = sum(len(rows) for m in MEMBERS for rows in facts_of(root, m).values())
        lm = model.load(root, MEMBERS)
        print(f"  {terms} terms, {nfacts} facts; the least model of all: " +
              ", ".join(f"{n} {len(lm.rows(n))}" for n in DERIVED))

        golden = os.path.join(HERE, "FINDINGS.golden")
        text = "".join(f + "\n" for f in sorted(set(findings)))
        if update:
            open(golden, "w").write(text)
            print(f"FINDINGS.golden written: {len(set(findings))} findings")
        elif not os.path.exists(golden) or open(golden).read() != text:
            print("FINDINGS DIFFER from FINDINGS.golden (read them; --update when they are what the vocabularies say)")
            bad = True
        print("INCONSISTENT CHECK" if bad else "CHECKED: as FINDINGS.golden says")
        return 1 if bad else 0
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
