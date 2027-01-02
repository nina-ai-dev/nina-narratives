#!/usr/bin/env python3
"""The ontology's consistency, and the gate a candidate row passes before a person is asked to approve it.

  1. each domain compiles with exactly the domains it says it needs (% needs:)
  2. the flaw_* relations each domain defines are empty; one bad row for each shows it can fire
  3. what is left open (LLP cannot test absence, so it is listed here and held by default)
  4. Nina's existing skills as deeds on classes
  5. public vocabulary alignment coverage
  6. size, as classes are added

    ontology/check.py                              all of the above; exit 1 on a flaw
    ontology/check.py alignment                    just the public vocabulary coverage check
    ontology/check.py gate DOMAIN 'row(a, b).'     a candidate row: compiles? consistent? which traces change?

The traces themselves are ontology/pysim.py. METISC: the compiler (default: the sibling perotheia-packages).
"""
import glob, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units  # noqa: E402  (where a unit is: ontology/units.py)

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = HERE
ORDER = "classes qualities evidence activity influence remedy dialogue agency meaning security pursuit attention again pick reach".split()
HEAD = "catalog sim 1.\nlayers (dyn).\nstages (act).\n"


def _metisc():
    if os.environ.get("METISC"):
        return os.environ["METISC"]
    for up in ("..", "../..", "../../.."):
        p = os.path.join(HERE, up, "perotheia-packages", "metis-lang", "src", "metisc")
        if os.path.exists(p):
            return os.path.abspath(p)
    return os.path.expanduser("~/repo/perotheia-packages/metis-lang/src/metisc")


METISC = _metisc()


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    return r.stdout + r.stderr


def needs(root, d):
    m = re.search(r"^% needs: (.*)$", open(units.path(root, d, d + ".llp")).read(), re.M)
    return [x for x in m.group(1).split() if x != "-"]


def type_terms(root, car=False):
    """{type: its members}. car: with the classes only a car has (classes/car.llp, a part of the same cut)."""
    types = {}
    for domain in ORDER:
        with open(units.path(root, domain, "facts.llp")) as facts:
            # a subtype's members are its parent's terms (type ported < class {…}: classes only a port brings)
            text = facts.read()
        if car and domain == "classes":
            text += open(os.path.join(root, "classes", "car.llp")).read()
        under = {}
        for name, parent, body in re.findall(r"^type (\w+)(?: < (\w+))? \{([^}]*)\}", text, re.M):
            key = under[name] = under.get(parent, parent) or name     # a subtype of a subtype: its whole's whole
            types[key] = types.get(key, []) + re.sub(r"%[^\n]*", "", body).split()
    return types


def check_alignment(root):
    from pathlib import Path
    from urllib.parse import urlsplit
    import yaml

    terms = type_terms(root, car=True)
    terms["relation"] = ("ahead", "coming", "over_for", "noted", "wanted", "settles", "piles", "undoes", "consented", "lapsed", "revoked", "may", "barred", "owed", "requested", "unquoted")
    path = Path(units.path(str(root), "meaning", "align.yaml"))
    try:
        table = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError) as exc:
        print(f"  {path.name}: {exc}")
        return False
    if not isinstance(table, dict):
        print(f"  {path.name}: expected a mapping by ontology type")
        return False

    def good(row):
        return (isinstance(row["iri"], str) and not any(char.isspace() for char in row["iri"])
                and urlsplit(row["iri"]).scheme in {"http", "https"} and urlsplit(row["iri"]).netloc
                and row["match"] in terms["match"])

    failures = [f"unknown alignment group {name}" for name in sorted(set(table) - set(terms))]
    mapped = local = cited = 0
    for name, expected in terms.items():
        rows = table.get(name, {})
        if not isinstance(rows, dict):
            failures.append(f"{name}: expected an alignment for each term")
            continue
        failures.extend(f"{name}.{term}: unknown term" for term in sorted(set(rows) - set(expected)))
        for term in expected:
            row = rows.get(term)
            if isinstance(row, dict) and set(row) == {"nina_only"} and isinstance(row["nina_only"], str) and row["nina_only"].strip():
                local += 1
            elif isinstance(row, dict) and set(row) == {"cites", "match"} and isinstance(row["cites"], str) and row["cites"].strip() \
                    and row["match"] in terms["match"]:
                cited += 1   # a standard that publishes no IRIs (ISO 24617-2): its data category, by name
            elif isinstance(row, dict) and set(row) - {"also"} == {"iri", "match"} and good(row) and all(
                    isinstance(more, dict) and set(more) == {"iri", "match"} and good(more) for more in row.get("also", [])):
                mapped += 1 + len(row.get("also", []))   # also: the same term in further vocabularies (WoT, Brick, ODRL, DPV)
            else:
                failures.append(f"{name}.{term}: needs an absolute IRI and SKOS match, a standard cited by name, or a nina_only reason")
    print(f"  alignment: {mapped} external mappings, {cited} cited by name, {local} local terms, {len(failures)} findings")
    for failure in failures:
        print(f"    {failure}")
    return not failures


def closure(root, d):
    out = []
    for n in needs(root, d):
        out += [x for x in closure(root, n) if x not in out]
    return out + [d]


def program(root, domains, extra=""):
    """A program of these domains, in the fixed order: schema, then knowledge, for each."""
    ds = [d for d in ORDER if d in domains]
    header = HEAD.replace("stages (act).", "stages (act remedies price_remedies).") if "remedy" in ds else HEAD
    return header + "".join(f'include "{units.at(root, d)}/{d}.llp".\ninclude "{units.at(root, d)}/facts.llp".\n' for d in ds) + extra


def write(root, name, text):
    p = os.path.join(root, name)
    open(p, "w").write(text)
    return p


def schema(root):
    """Every bwd relation and every pred, with its argument types and the domain that declares it."""
    bwd, pred = {}, {}
    for d in ORDER:
        s = open(units.path(root, d, d + ".llp")).read()
        for n, a in re.findall(r"^bwd (\w+)\(([^)]*)\)", s, re.M):
            bwd[n] = ([x.strip() for x in a.split(",")], d)
        for n, a in re.findall(r"^pred (\w+)(?:\(([^)]*)\))? :", s, re.M):
            pred[n] = ([x.strip() for x in a.split(",")] if a else [], d)
    return bwd, pred


def extents(root, domains, names, bwd):
    """The members of derived relations, read off the compiler's grounding (no closure is redone here)."""
    extra = "namespace audit produce (dyn).\npred probe : audit.\n"
    for n in names:
        vs = [f"V{i}" for i in range(len(bwd[n][0]))]
        extra += f"pred got_{n}({', '.join(bwd[n][0])}) : audit.\n"
    extra += "stage act {\n" + "".join(
        f"  %% .\n  list_{n} [dyn] : $probe * {n}({', '.join(f'V{i}' for i in range(len(bwd[n][0])))}) -o got_{n}({', '.join(f'V{i}' for i in range(len(bwd[n][0])))}).\n"
        for n in names) + "}\n"
    p = write(root, "audit_case.llp", program(root, domains, extra))
    wire = sh(METISC, "--wire", p)
    # a program the compiler grounds no wire for is an error, never relations that hold nothing (an open type with no
    # members is refused by --wire, and --diagnostics does not list it: every flaw then read as absent)
    err = [l for l in sh(METISC, "--diagnostics", p).splitlines() if l.startswith("error")]
    err += [l for l in wire.splitlines() if l.startswith("error") and l not in err]
    os.remove(p)
    got = {n: set() for n in names}
    for n, args in re.findall(r"o got_(\w+)\(([^)]*)\) 1", wire):
        got[n].add(tuple(args.split(",")))
    return got, err


BAD = [  # (the flaw, the domain whose knowledge gets the row, the row)
    ("flaw_cycle", "classes", "sub_class(thing, cooking)."), ("flaw_class", "classes", "sub_class(service_agent, device)."),
    ("flaw_level", "qualities", "opposite(fair, fair)."), ("flaw_carry", "qualities", "carries(noise, here, here)."),
    ("flaw_rank", "evidence", "outranks(assumed, sensed)."), ("flaw_peer", "evidence", "peer(sensed, forecast)."),
    ("flaw_mark", "activity", "lasting(pause, cooking)."), ("flaw_undo", "activity", "undoes(set, set)."), ("flaw_start", "activity", "steady(begin)."), ("flaw_kept", "activity", "loose(lighting)."), ("flaw_again", "activity", "piles(begin)."), ("flaw_back", "activity", "final(begin)."),
    ("flaw_order", "activity", "precedes(cleaning, cooking)."),
    ("flaw_supply", "activity", "uses_up(cooking, music)."), ("flaw_user", "activity", "uses_up(food, cleaner)."), ("flaw_ends_by", "activity", "ends_by(door, shut, closure)."),
    ("flaw_push", "influence", "pushes(cooking, temperature, low)."), ("flaw_self", "influence", "pushes(gathering, noise, high)."),
    ("flaw_ease", "remedy", "eases(raise, play, noise)."), ("flaw_shield", "remedy", "shields(shut, opening, noise, here)."),
    ("flaw_draw", "remedy", "draws(cooking, outside)."),
    ("flaw_spoil", "influence", "spoils(journey, leg)."),
    ("flaw_left", "qualities", "amiss(humidity, high)."), ("flaw_minded", "influence", "minds(sleep, humidity, high)."),
    ("flaw_grave", "influence", "grave(cooking, temperature, high)."),
    ("flaw_may", "agency", "barred(owner, begin)."), ("flaw_force", "agency", "waits(question)."), ("flaw_dire", "influence", "dire(cooking)."), ("flaw_without", "activity", "without(rest, sleep)."), ("flaw_match", "meaning", "hints(exact)."),
    ("flaw_function", "dialogue", "broader(question, check_question)."),
    ("flaw_via", "security", "mute(room)."), ("flaw_grant", "security", "withheld(one_person, read)."),
]


def answered(root):
    """A request is answered from asked(..), asker(..) and the readings (each pred whose comment says "a reading"). →
    the rules that could run then, and those of them that use going(..). Predicates only, and going(..) taken as there,
    so it may name a rule that cannot run, and never misses one that can.

    A Nina whose home requests are not asked about (installed plugins with the gate off, 2026-12-01) is not told what
    they started: her answers may not depend on it. If a rule here must use going(..), that has to change first."""
    has = {"asked", "asker", "going"}
    for d in ORDER:
        has |= set(re.findall(r"^pred (\w+)[^%\n]*% a reading\b", open(units.path(root, d, d + ".llp")).read(), re.M))
    rules = {}  # each ground event: the predicates it needs, and those it makes
    for line in sh(METISC, "--wire", os.path.join(root, "sim", "world.llp")).splitlines():
        if not line.startswith(("E ", "L ")):
            continue
        head, *parts = line.split(" ; ")
        need, make = set(), set()
        for part in parts:
            kind, *rest = part.split()
            if kind == "w":                            # a weight reference (remedy's w_remedy): no predicate
                continue
            if kind not in ("c", "p", "o"):
                raise SystemExit("check.py: a part of a ground event it does not know: " + part)
            (make if kind == "o" else need).update(a.split("(")[0] for a in rest[::2])
        rules.setdefault((head.split()[-1].split("[")[0], frozenset(need)), set()).update(make)
    ran = set()
    while True:
        new = {r for r in rules if r not in ran and r[1] <= has}
        if not new:
            return {n for n, _ in ran}, {n for n, need in ran if "going" in need}
        ran |= new
        has |= set().union(*(rules[r] for r in new))


GOING = [  # (what it tries, the rule added to activity, is it caught?)
    ("a doubt while one goes on", "weigh(D, K) * $going(K) -o doubt(D, K)", True),
    ("the same in two steps, by over_for", "weigh(D, K) * applying(resume, K) -o over_for(K)", True),
    ("what is done, not what is asked", "noted(pause, K) * $going(K) -o next_up(K)", False),
]


def with_row(tmp, name, domain, row):
    root = os.path.join(tmp, name)
    shutil.copytree(SRC, root)
    open(units.path(root, domain, "facts.llp"), "a").write(row + "\n")
    return root


def flaws(root, bwd):
    names = [n for n in bwd if n.startswith("flaw_")]
    got, err = extents(root, ORDER, names, bwd)
    return {n: sorted(v) for n, v in got.items() if v}, err


def gate(domain, row):
    """A candidate row → (accepted for a person's approval?, what to tell them)."""
    import pysim
    tmp = tempfile.mkdtemp()
    try:
        root = with_row(tmp, "candidate", domain, row)
        bwd, _ = schema(root)
        found, err = flaws(root, bwd)
        if err:
            return False, "turned back, it does not compile: " + re.sub(r"\s+", " ", err[0])[:120]
        if found:
            return False, "turned back, inconsistent: " + "; ".join(f"{n}{v[0]}" for n, v in found.items())
        changed = []
        for d in ORDER + ["all"]:
            folder = os.path.join(root, "sim") if d == "all" else units.path(root, d, "sim")
            for script in sorted(f for f in os.listdir(folder) if f.endswith(".repl")):
                got, _ = pysim.final_state(os.path.join(folder, "world.llp"), os.path.join(folder, script), 1)
                want = open(os.path.join(folder, script[:-5] + ".out")).read().split("---\n")
                if got is None or "".join(a + "\n" for a in got) not in want:
                    changed.append(f"{d}/{script[:-5]}")
        return True, "consistent; " + (f"changes {len(changed)} trace(s): {', '.join(changed)}" if changed else "changes no trace") + "; for a person to approve"
    finally:
        shutil.rmtree(tmp)


def chain_faults(members, first, nxt, last):
    """An order to walk (remedy easer_next, drawer_next; influence opposer_next): each member once, from its one first to its one
    last; a member missing, a fork (two nexts, or two before one), or a loop is a fault."""
    faults = []
    succ, pred = {}, {}
    for a, b in nxt:
        if a in succ:
            faults.append(f"{a} has two nexts ({succ[a]}, {b})")
        if b in pred:
            faults.append(f"{b} comes after two ({pred[b]}, {a})")
        succ[a], pred[b] = b, a
    if len(first) != 1 or len(last) != 1:
        faults.append(f"first {sorted(first)}, last {sorted(last)} (one each)")
        return faults
    (f,), (l,) = first, last
    seen, at = [], f
    while at is not None and at not in seen:
        seen.append(at)
        at = succ.get(at)
    if at is not None:
        faults.append(f"a loop at {at}")
    elif seen[-1] != l:
        faults.append(f"the walk ends at {seen[-1]}, not at its last {l}")
    missing = sorted(set(members) - set(seen))
    if missing:
        faults.append("not on it: " + ", ".join(missing))
    stray = sorted(set(seen) - set(members))
    if stray:
        faults.append("on it and no member: " + ", ".join(stray))
    return faults


# a done form of a deed: her sentence for doing(D, K) is an intention her host may still not carry (it is said as done
# only from the member's carry, loopSayDone: rules-run-on step 4, A1, "I turned on the dehumidifier" when it was not)
DONE = re.compile(r"\b(began|begun|ended|paused|stopped|started|turned|switched|opened|closed|shut|lowered|raised|"
                  r"did|done|has|have|had|\w+ed)\b", re.I)
INTENT = re.compile(r"\b(will|am to|shall|going to)\b", re.I)


def doing_sentences(root):
    """The %% sentence of every rule that concludes doing(...): it says an intention, never a done form → faults."""
    faults = []
    for f in sorted(glob.glob(os.path.join(root, "**", "*.llp"), recursive=True)):
        said, text = None, ""
        for line in open(f):
            st = line.strip()
            if st.startswith("%%"):
                said, text = st[2:].strip(), ""
                continue
            if not st or st.startswith("%"):
                continue
            text += " " + re.sub(r"%.*", "", st)
            if not text.rstrip().endswith("."):
                continue
            if "-o" in text and re.search(r"\bdoing\(", text.split("-o", 1)[1]):
                name = text.split("[", 1)[0].split()[-1] if "[" in text else text.split(":", 1)[0].split()[-1]
                if said is None or not INTENT.search(said) or DONE.search(said.replace("{D}", "").replace("{K}", "")):
                    faults.append(f"{os.path.relpath(f, root)} {name}: {said!r}")
            said, text = None, ""
    return faults


def main():
    if sys.argv[1:2] == ["alignment"]:
        return 0 if check_alignment(SRC) else 1
    if sys.argv[1:2] == ["gate"]:
        ok, why = gate(sys.argv[2], sys.argv[3])
        print(why)
        return 0 if ok else 1
    tmp = tempfile.mkdtemp()
    root = os.path.join(tmp, "base")
    shutil.copytree(SRC, root)
    bwd, pred = schema(root)
    bad = False

    print("== 1. each domain with exactly what it says it needs")
    for d in ORDER:
        p = write(root, "alone_case.llp", program(root, closure(root, d)))
        err = [l for l in sh(METISC, "--diagnostics", p).splitlines() if l.startswith("error")]
        n = sum(l.startswith("E ") for l in sh(METISC, "--wire", p).splitlines())
        os.remove(p)
        s = open(units.path(root, d, d + ".llp")).read()
        n_rel, n_rule = len(re.findall(r"^bwd ", s, re.M)), len(re.findall(r"^  \w+ \[dyn\]", s, re.M))
        n_row = len(re.findall(r"\w+\([^()]*\)\.", re.sub(r"%.*", "", open(units.path(root, d, "facts.llp")).read())))
        bad |= bool(err)
        print(f"  {d:10} needs {', '.join(needs(root, d)) or '-':38} relations {n_rel:2}  rules {n_rule:2}  rows {n_row:3}  ground events {n:4}  {'compiles' if not err else 'ERROR ' + err[0][:80]}")
    n_all = sum(l.startswith("E ") for l in sh(METISC, "--wire", os.path.join(root, "sim", "world.llp")).splitlines())
    print(f"  all eight (ontology.llp): {n_all} ground events")

    print("\n== 2. consistency: the flaws each domain defines")
    found, err = flaws(root, bwd)
    names = [n for n in bwd if n.startswith("flaw_")]
    bad |= bool(found) or bool(err)
    print(f"  {len(names)} kinds of flaw; found in the knowledge as it stands: {sum(map(len, found.values()))}" + "".join(f"\n    {n}: {v}" for n, v in found.items()))
    if err:
        print("  the audit does not compile, so no flaw can be read: " + err[0][:160])
    print("  one bad row for each, to see that it is caught:")
    for flaw, d, row in BAD:
        got, e = flaws(with_row(tmp, "bad-" + flaw, d, row), bwd)
        hit = got.get(flaw)
        bad |= not hit
        print(f"    {'caught' if hit else 'UNREAD' if e else 'MISSED'}  {row:42} {flaw}{hit[0] if hit else ''}")
    print("  flaws with no bad row tried:", sorted(set(names) - {f for f, _, _ in BAD}) or "none")

    print("\n== 3. what is left open")
    got, _ = extents(root, ORDER, ["applying", "milding", "lastingly", "allowed", "barred", "beats", "peers", "above", "can_object",
                                   "way_of", "shows_within", "easer_first", "easer_next", "easer_last", "opposer_first",
                                   "opposer_next", "opposer_last", "drawer_first", "drawer_next", "drawer_last", "eases", "easing",
                                   "pushing", "draws", "pushes", "pusher_first", "pusher_next", "pusher_last",
                                   "pusher_none", "trouble"], bwd)
    # every way of a wish has its time (pursuit facts.llp, shows_within): a way with none is never told done
    timed = {(k, q) for k, q, _ in got["shows_within"]}
    untimed = sorted({(k, q) for _, k, q in got["way_of"]} - timed)
    spare = sorted(timed - {(k, q) for _, k, q in got["way_of"]})
    bad |= bool(untimed)
    print(f"  ways of a wish with no time to show (shows_within): {len(untimed)} of {len(got['way_of'])}" + "".join(f"\n    {k} {q}" for k, q in untimed)
          + (f"\n  a time for what is no way: {', '.join(f'{k} {q}' for k, q in spare)}" if spare else ""))
    types = type_terms(root)
    # the three orders the remedy walk goes by (every way of a look pooled once): each a chain over its table's members
    one = lambda n: {x for (x,) in got[n]}
    functions = {a for a, b in got["above"] if b == "function"}
    for name, members, first, nxt, last in [
            ("easer_next", sorted({d for d, _, _ in got["easing"]}),   # its rows and its rules (end eases a function)
            one("easer_first"), got["easer_next"], one("easer_last")),
            ("opposer_next", sorted({k for k, _, _ in got["pushing"] if k in functions}), one("opposer_first"), got["opposer_next"], one("opposer_last")),
            ("drawer_next", sorted({k for k, _ in got["draws"]}), one("drawer_first"), got["drawer_next"], one("drawer_last"))]:
        faults = chain_faults(members, first, nxt, last)
        bad |= bool(faults)
        print(f"  the walk's order {name}: {len(members)} members, " + ("a chain" if not faults else "FAULTS: " + "; ".join(faults)))
    # what she says of a deed her rules conclude she does is what she means to do (A1, step 4)
    faults = doing_sentences(root)
    bad |= bool(faults)
    print("  a doing said as an intention, never as done: " + ("yes" if not faults else "NO: " + "; ".join(faults)))
    # a why's walk over what drives its quality to its level (influence's local, far): one chain a quality and level
    # over its pushes rows; every trouble level of every quality has a walk or pusher_none (else a wish of it waits
    # for a walk that never ends: way_blind, start_remedies)
    pushed = {(q, l) for _, q, l in got["pushes"]}
    faults = []
    for q, l in sorted(pushed):
        f = chain_faults(sorted({j for j, a, b in got["pushes"] if (a, b) == (q, l)}),
                         {j for a, b, j in got["pusher_first"] if (a, b) == (q, l)},
                         {(j, n) for a, b, j, n in got["pusher_next"] if (a, b) == (q, l)},
                         {j for a, b, j in got["pusher_last"] if (a, b) == (q, l)})
        faults += [f"{q} {l}: {x}" for x in f]
    keyed = {(a, b) for a, b, *_ in got["pusher_first"] | got["pusher_next"] | got["pusher_last"]}
    faults += [f"{q} {l}: a walk and nothing pushes it there" for q, l in sorted(keyed - pushed)]
    none = set(got["pusher_none"])
    faults += [f"{q} {l}: pusher_none, and something pushes it there" for q, l in sorted(none & pushed)]
    faults += [f"{q} {l}: neither a walk nor pusher_none" for q in types["quality"] for (l,) in sorted(got["trouble"])
               if (q, l) not in pushed | none]
    bad |= bool(faults)
    print(f"  a why's walk (pusher_next): {len(pushed)} qualities and levels, {len(none)} none, "
          + ("each a chain" if not faults else "FAULTS: " + "; ".join(faults)))
    # whatever concludes or asserts a why gives its looking (the walk starts from it): her rules' heads, the traces
    lookless = []
    for f in sorted(glob.glob(os.path.join(root, "**", "*.llp"), recursive=True)):
        for st in re.findall(r"[^.]*?-o[^.]*\.", re.sub(r"%.*", "", open(f).read())):
            head = st.split("-o", 1)[1]
            lookless += [f"{os.path.relpath(f, root)}: why({a},{b})" for a, b in re.findall(r"\bwhy\((\w+),\s*(\w+)\)", head)
                         if not re.search(r"\blooking\(%s,\s*%s\)" % (a, b), head)]
    for f in sorted(glob.glob(os.path.join(root, "**", "*.repl"), recursive=True)):
        for part in re.split(r"^run\b.*$", open(f).read(), flags=re.M):
            for a, b in re.findall(r"^(?:assert|#init) why\((\w+),(\w+)\)", part, re.M):
                if not re.search(r"^(?:assert|#init) looking\(%s,%s\)" % (a, b), part, re.M):
                    lookless.append(f"{os.path.relpath(f, root)}: why({a},{b})")
    # ... and gen.py's cases (a line that gives a why gives its looking)
    for i, line in enumerate(open(os.path.join(root, "gen.py")), 1):
        if re.search(r"\bwhy\(", line) and not line.lstrip().startswith("#") and "looking(" not in line:
            lookless.append(f"gen.py:{i}: a why with no looking")
    bad |= bool(lookless)
    print("  every why given with its looking (rules, traces, gen.py's cases): " + ("yes" if not lookless else "NO: " + "; ".join(lookless)))
    leaf = [k for k in types["class"] if not any(a != k and b == k for a, b in got["above"])]
    un = sorted((d, k) for d, k in got["applying"] if k in leaf and (d, k) not in got["milding"] | got["lastingly"])
    print(f"  classes {len(types['class'])} ({len(leaf)} with nothing under them), deeds {len(types['deed'])}, qualities {len(types['quality'])}")
    print(f"  deeds that apply to a lowest class and are not marked mild or lasting (so not carried out): {len(un)}: " + ", ".join(f"{d} {k}" for d, k in un))
    lasting = got["applying"] & got["lastingly"]
    unchecked = sorted(lasting - got["can_object"])
    print(f"  lasting deeds that require fresh consent without an objection check: {len(unchecked)} of {len(lasting)}: "
          + ", ".join(f"{d} {k}" for d, k in unchecked))
    gaps = [(r, d) for r in types["role"] for d in types["deed"] if ((r, d) in got["allowed"]) + ((r, d) in got["barred"]) != 1]
    bad |= bool(gaps)
    print(f"  role and deed pairs neither allowed nor barred, or both: {len(gaps)} {gaps or ''}")
    pairs = [(a, b) for i, a in enumerate(types["origin"]) for b in types["origin"][i + 1:]]
    und = [(a, b) for a, b in pairs if ((a, b) in got["beats"]) + ((b, a) in got["beats"]) + ((a, b) in got["peers"]) != 1]
    bad |= bool(und)
    print(f"  pairs of sources with no order between them, or two: {len(und)} of {len(pairs)} {und or ''}")
    uses = {}
    for d in ORDER:
        s = open(units.path(root, d, d + ".llp")).read()
        for rule, lhs in re.findall(r"^  (\w+) \[dyn\] : (.*?)-o", s, re.M | re.S):
            for dollar, name in re.findall(r"(\$?)\b(\w+)(?:\(|\s|\*)", lhs):
                if name in pred:
                    uses.setdefault(name, {"spent": set(), "read": set()})["read" if dollar else "spent"].add(d)
    print("  atoms spent by rules of more than one domain (one beat's question, answered in steps): " + (", ".join(sorted(f"{n} ({', '.join(sorted(u['spent']))})" for n, u in uses.items() if len(u["spent"]) > 1)) or "none"))
    print("  atoms one rule spends and another only reads (the host gives one question a beat): " + ", ".join(sorted(n for n, u in uses.items() if u["spent"] and u["read"])))

    print("  an answer does not depend on what she has going:")
    ran, use = answered(root)
    blind = {"object", "object_usual"} - ran  # the rules that doubt: without them this would prove nothing
    bad |= bool(use) or bool(blind)
    print(f"    {len(ran)} rules can run when she is asked; of them use going(..): {', '.join(sorted(use)) or 'none'}" + (f"; NOT FOLLOWED: {sorted(blind)}" if blind else ""))
    for i, (what, rule, want) in enumerate(GOING):
        r = os.path.join(tmp, f"going{i}")
        shutil.copytree(SRC, r)
        p = units.path(r, "activity", "activity.llp")
        t = open(p).read()
        open(p, "w").write(t.replace("stage act {\n", f"stage act {{\n  %% .\n  tried [dyn] : {rule}.\n", 1))
        err = [l for l in sh(METISC, "--diagnostics", os.path.join(r, "sim", "world.llp")).splitlines() if l.startswith("error")]
        ok = not err and bool(answered(r)[1]) == want
        bad |= not ok
        print(f"    {('caught' if want else 'let by') if ok else 'WRONG '}  {what}: {rule}" + (f" ({err[0][:100]})" if err else ""))

    print("\n== 4. Nina's domains, each one's verbs as deeds on classes (its port, checked by the compiler; ports.py)")
    import ports
    n_verbs = n_held = 0
    for folder in ports.everywhere():
        try:
            b = ports.read(folder)
            why = ports.check(b, folder)
            if (folder / "port.rows").read_text() != ports.compiled(folder):
                why.append("port.rows is not its port.llp: ontology/ports.py --write")
        except (ValueError, OSError) as e:
            b, why = {"offers": {}, "observes": {}}, [str(e)]
        held = [v for v, o in b["offers"].items() if (o["deed"], o["class"]) in got["lastingly"]]
        n_verbs, n_held, bad = n_verbs + len(b["offers"]), n_held + len(held), bad or bool(why)
        print(f"  {folder.name:12} {b.get('kind') or '%2d deeds' % len(b['offers'])}" + (f"; held for a second look: {', '.join(held)}" if held else "")
              + "".join(f"; observes {o['quality']} {o['sphere']} {o['level']} ({p})" for p, o in b["observes"].items())
              + (("; WRONG: " + "; ".join(why)) if why else ""))
    print(f"  {n_verbs} verbs are deeds on classes; {n_held} of them are lasting")
    import providers   # her skills as interfaces (provides.yaml): each one's classes and deeds hers, each port row a skill's
    po = providers.ontology()
    tf = providers.table_flaws(po)
    bad |= bool(tf)
    print(f"  {len(po['skills'])} skills as interfaces (provides.yaml; providers.py --interface): "
          f"{sum(len(po['provides'].get(k) or []) for k in ('carriers', 'stocks', 'plans', 'occurrences', 'advice'))} port rows, each a skill's; "
          f"{len(po['judged'])} vocabulary classes judged as one of her {len(po['hers'])}" + (("; WRONG: " + "; ".join(tf)) if tf else ""))

    print("\n== 5. meaning alignment")
    bad |= not check_alignment(SRC)

    print("\n== 6. size")
    for extra in (0, 44, 132):
        r = os.path.join(tmp, f"big{extra}")
        shutil.copytree(SRC, r)
        p = os.path.join(r, "classes", "facts.llp")
        s = open(p).read()
        more = [f"more{i}" for i in range(extra)]
        open(p, "w").write(s.replace("weather rain", " ".join(more) + " weather rain") + "".join(f"sub_class({n}, procedure).\n" for n in more))
        print(f"  {len(types['class']) + extra:3} classes: {sum(l.startswith('E ') for l in sh(METISC, '--wire', os.path.join(r, 'sim', 'world.llp')).splitlines())} ground events")
    shutil.rmtree(tmp)
    print("\n" + ("INCONSISTENT" if bad else "CONSISTENT"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    sys.exit(main())
