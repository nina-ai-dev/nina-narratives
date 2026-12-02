#!/usr/bin/env python3
"""Generated tests of the ontology (nina-lead): every combination a domain can be given, against an oracle of its own.

The oracle reads only the knowledge (*/facts.llp) and says in Python what the README says must be concluded; the real
rules run in metisc, each case with several seeds. A case fails when the rules conclude something else, or when the
seeds disagree (the answer is then a matter of chance). Most cases must conclude nothing.

    METISC=... ontology/gen.py [agency own evidence causes clash foresee weigh remedy activity]
"""
import itertools, os, re, subprocess, sys, tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
METISC = os.environ.get("METISC") or os.path.join(HERE, "../../perotheia-packages/metis-lang/src/metisc")
DOMAINS = "classes qualities evidence activity influence remedy agency meaning".split()
SEEDS = 4
TMP = tempfile.mkdtemp(prefix="onto-gen-")

# ── the knowledge ──
TEXT = {d: re.sub(r"%.*", "", open(os.path.join(HERE, d, "facts.llp")).read()) for d in DOMAINS}
ALL = "\n".join(TEXT.values())
F = {}
for name, args in re.findall(r"(?:^|[\s.])(\w+)\(([\w, ]+)\)\.", ALL):
    F.setdefault(name, set()).add(tuple(a.strip() for a in args.split(",")))
TYPES = {n: b.split() for n, b in re.findall(r"type (\w+) \{([^}]*)\}", ALL)}
K, D, Q, L, S, R, O, P = (TYPES[t] for t in "class deed quality level sphere role origin daypart".split())
f = lambda n: F.get(n, set())

UP = {k: {k} for k in K}
for _ in K:
    for a, b in f("is_a"):
        for k in K:
            if a in UP[k]:
                UP[k].add(b)
def under(rel):
    """rel(x.., class) holds for a class when it does for one above it (the class is the given argument)."""
    return lambda d, k: any((d, j) in f(rel) for j in UP[k])
applying, mild, lasting = under("applies"), under("mild"), under("lasting")
pushing = {(k, q, l) for k in K for (j, q, l) in f("pushes") if j in UP[k]}
minding = {(k, q, l) for k in K for (j, q, l) in f("minds") if j in UP[k]}
opp = f("opposite") | {(b, a) for a, b in f("opposite")}
allowed = lambda r, d: (r, d) in f("may") or (r,) in f("free")
barred = lambda r, d: (r, d) in f("barred")
drives = {d for (d,) in f("drives")}

# ── the rules ──
def run(world, atoms):
    """The final state (without the inputs kept by a read) for each seed."""
    fd, path = tempfile.mkstemp(suffix=".llp", dir=TMP)
    with os.fdopen(fd, "w") as h:
        h.write('catalog gen 1.\nprovenance text "generated" "2026-12-01".\ninclude "world.llp".\n')
        h.write("".join("#init %s %d\n" % (a, n) for a, n in Counter(atoms).items()))
        h.write("#steps 60\n#seeds %d\n" % SEEDS)
    cwd = os.path.join(HERE, "sim") if world == "all" else os.path.join(HERE, world, "sim")
    r = subprocess.run([METISC, "--run", path], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120,
                       env={**os.environ, "METIS_CATALOG": cwd})
    os.remove(path)
    out = []
    for line in re.findall(r"^F \d+ \S+ ?(.*)$", r.stdout, re.M):
        out.append(Counter({a: int(n) for a, n in (x.rsplit(":", 1) for x in line.split())}))
    if len(out) != SEEDS:
        raise RuntimeError("metisc: %s" % (r.stderr or r.stdout)[:300])
    return out

def conclusions(states, names):
    """What was concluded, of the predicates named, for each seed."""
    return [frozenset((a, n) for a, n in st.items() if a.split("(")[0] in names) for st in states]

# ── the cases: (label, world, atoms, predicates looked at, expected set of atoms or a predicate on it) ──
def agency():
    """Who may do what: every role, deed and class."""
    for r, d, k in itertools.product(R, D, K):
        a = "%s,%s" % (d, k)
        want = set()
        if applying(d, k):
            if barred(r, d): want = {"turned_away(%s)" % a}
            elif allowed(r, d) and mild(d, k): want = {"go(%s)" % a}
            elif allowed(r, d) and lasting(d, k):
                verdict = "weigh" if r == "owner" or objected(d, k, K) else "doubt"
                want = {"held(%s)" % a, "%s(%s)" % (verdict, a)}
        yield "%s asks to %s a %s" % (r, d, k), "agency", ["asked(%s)" % a, "asker(%s)" % r], "go held weigh doubt turned_away", want

def own():
    """Her own ideas: every deed and class."""
    for d, k in itertools.product(D, K):
        a, want = "%s,%s" % (d, k), set()
        if barred("nina", d): want = {"suggest(%s)" % a} if applying(d, k) else set()
        elif allowed("nina", d) and mild(d, k): want = {"propose(%s)" % a}
        elif allowed("nina", d) and lasting(d, k):
            verdict = "propose" if objected(d, k, K) else "suggest"
            want = {"%s(%s)" % (verdict, a)}
        yield "her idea: %s a %s" % (d, k), "agency", ["idea(%s)" % a], "propose suggest go held", want
    # A lasting idea is suggested if the check is missing or there is a current objection.
    for d, k in itertools.product(D, K):
        if not lasting(d, k) or not allowed("nina", d): continue
        a = "%s,%s" % (d, k)
        for p in P:
            yield "her idea: %s a %s, %s" % (d, k, p), "all", ["idea(%s)" % a, "part(%s)" % p], "propose suggest held", {("suggest(%s)" if not objected(d, k, K) or objected(d, k, [r for (q, r) in f("expects") if q == p]) else "propose(%s)") % a}
        for r in K:
            if d in drives: yield "her idea: %s a %s while a %s goes on here" % (d, k, r), "all", ["idea(%s)" % a, "at(%s,here)" % r], "propose suggest held", {("suggest(%s)" if not objected(d, k, K) or objected(d, k, [r]) else "propose(%s)") % a}

def objected(d, k, going):
    return d in drives and any(c == k and (x, q, l) in minding for (c, q, l) in pushing for x in going)

def evidence():
    beats = set(f("outranks"))
    for _ in O:
        beats |= {(a, d) for a, b in beats for c, d in beats if b == c}
    for a, b in itertools.product(O, O):
        if (a, b) in beats: want = {"stands(%s)" % a, "overruled(%s)" % b}
        elif (b, a) in beats: want = {"stands(%s)" % b, "overruled(%s)" % a}
        else: want = {"unsure(%s,%s)" % (a, b)}      # peers, or two of one kind: neither is believed over the other
        yield "%s and %s disagree" % (a, b), "evidence", ["differ(%s,%s)" % (a, b)], "stands overruled unsure", want

def causes():
    """Why is it so: every question, one occurrence, every sphere."""
    for q, l, k, s in itertools.product(Q, L, K, S):
        want = set()
        if (k, q, l) in pushing and (s == "here" or (q, s, "here") in f("carries")):
            want = {"cause(%s,%s,%s,%s)" % (q, l, k, s)}
        yield "%s is %s here, a %s is going on %s" % (q, l, k, s), "influence", ["why(%s,%s)" % (q, l), "at(%s,%s)" % (k, s)], "cause carried", want

def clash():
    """Two occurrences together: any pair, any sphere; when both are here, in whichever order the host names them."""
    bad = lambda c, d, s: {(q, l) for (x, q, l) in minding if x == c and (d, q, l) in pushing and (s == "here" or (q, s, "here") in f("carries"))}
    for c, d, s in itertools.product(K, K, S):
        ok = {"cause(%s,%s,%s,%s)" % (q, l, d, s) for q, l in bad(c, d, s)}
        if s == "here":
            ok |= {"cause(%s,%s,%s,here)" % (q, l, c) for q, l in bad(d, c, s)}
        yield "a %s here and a %s %s" % (c, d, s), "influence", ["joined(%s,%s,%s)" % (c, d, s)], "cause", (lambda got, ok=ok: (not got and not ok) or (len(got) == 1 and got <= ok))

def foresee():
    for c, d, s in itertools.product(K, K, S):
        ok = {"foreseen(%s,%s,%s,%s)" % (c, d, q, l) for (x, q, l) in minding if x == c and (d, q, l) in pushing and (s == "here" or (q, s, "here") in f("carries"))}
        yield "a %s is coming %s, a %s here" % (d, s, c), "influence", ["ahead(%s,%s)" % (d, s), "at(%s,here)" % c], "foreseen", (lambda got, ok=ok: (not got and not ok) or (len(got) == 1 and got <= ok))

def weigh():
    """The second look at every lasting deed, with what goes on here and with each part of the day."""
    for d, k in itertools.product(D, K):
        if not lasting(d, k): continue
        a = "%s,%s" % (d, k)
        for r in K:
            bad = d in drives and any((k, q, l) in pushing for (x, q, l) in minding if x == r)
            yield "%s a %s while a %s goes on here" % (d, k, r), "influence", ["weigh(%s)" % a, "at(%s,here)" % r], "doubt weigh", {"doubt(%s)" % a} if bad else {"weigh(%s)" % a}
        for p in P:
            bad = d in drives and any((k, q, l) in pushing for (pp, r) in f("expects") if pp == p for (x, q, l) in minding if x == r)
            yield "%s a %s, %s" % (d, k, p), "influence", ["weigh(%s)" % a, "part(%s)" % p], "doubt weigh", {"doubt(%s)" % a} if bad else {"weigh(%s)" % a}

def remedy():
    """All eight together, from a question to what she would do: every cause, with each level outside (or none known)."""
    for (k, q, l), s in itertools.product(sorted(pushing), S):
        if not (s == "here" or (q, s, "here") in f("carries")): continue
        for out in L + [None]:
            if s != "here" and out: continue
            ideas = set()
            for (j, q2, m) in pushing:
                if q2 == q and "function" in UP[j] and (m, l) in opp and applying("begin", j): ideas.add(("begin", j))
            if s == "here" and out and out != l and (q, "outside", "here") in f("carries"):
                for (j, sp) in f("draws"):
                    if sp == "outside" and applying("begin", j): ideas.add(("begin", j))
            for (e, j, q2) in f("eases"):
                if q2 == q and j in UP[k] and applying(e, k): ideas.add((e, k))
            if s != "here":
                for (e, j, q2, s2) in f("shields"):
                    if (q2, s2) == (q, s): ideas.add((e, j))
            if s == "here" and out == l and (q, "outside", "here") in f("carries"):   # it is so outside too, and comes in
                for (e, j, q2, s2) in f("shields"):
                    if (q2, s2) == (q, "outside"): ideas.add((e, j))
            yield ("why is %s %s: a %s %s, outside %s" % (q, l, k, s, out), "all", ["why(%s,%s)" % (q, l), "at(%s,%s)" % (k, s)] + (["level_is(%s,outside,%s)" % (q, out)] if out else []),
                   "propose suggest idea", (lambda got, ideas=ideas: check_ideas(got, ideas)))

def check_ideas(got, ideas):
    """Each way of helping finds at most one deed, so what comes out is some of the ideas, one for each way that has any."""
    said = {re.match(r"(?:propose|suggest|idea)\((\w+),(\w+)\)", a).groups() for a in got}
    ways = lambda xs: len({("begin" if d == "begin" else d) for d, _ in xs})
    return said <= ideas and bool(said) == bool(ideas) and not any(a.startswith("idea(") for a in got) and ways(said) == ways(ideas)

def activity():
    """Begin, end, begin again: every class; and what is short for what is coming, also two that are coming."""
    for k in K:
        occ = "occurrence" in UP[k]
        yield "a %s begins" % k, "activity", ["noted(begin,%s)" % k], "going over", {"going(%s)" % k} if occ else set()
        nxt = {"next_up(%s)" % n for (a, n) in f("precedes") if a == k}
        yield "a %s ends" % k, "activity", ["noted(end,%s)" % k, "going(%s)" % k], "going next_up", nxt
    users = lambda s: [c for c in K if any((j, s) in f("uses_up") for j in UP[c])]
    for s, c in itertools.product(K, K):
        want = {"idea(add,entry)", "wanted_for(%s,%s)" % (s, c)} if c in users(s) and applying("add", "entry") else set()   # an entry on a list: nobody offers add on a supply
        yield "%s is short, a %s is coming" % (s, c), "activity", ["short(%s)" % s, "coming(%s)" % c], "idea wanted_for", want
    for s in K:
        for c, d in itertools.combinations(users(s), 2):
            yield "%s is short, a %s and a %s are coming" % (s, c, d), "activity", ["short(%s)" % s, "coming(%s)" % c, "coming(%s)" % d], "idea wanted_for", (lambda got: len(got) >= 2)

FAMILIES = [agency, own, evidence, causes, clash, foresee, weigh, remedy, activity]

def one(case):
    label, world, atoms, names, want = case
    try:
        seen = conclusions(run(world, atoms), set(names.split()))
    except Exception as e:
        return label, "ERROR %s" % str(e)[:160], False
    if len(set(seen)) > 1:
        return label, "CHANCE: " + " | ".join(sorted({" ".join(sorted(a for a, _ in x)) or "nothing" for x in seen})), None
    got = {a for a, _ in seen[0]}
    good = want(got) if callable(want) else got == want
    if any(n > 1 for _, n in seen[0]): return label, "TWICE: %s" % sorted(seen[0]), False
    return label, None if good else "got %s%s" % (sorted(got) or "nothing", "" if callable(want) else ", want %s" % (sorted(want) or "nothing")), bool(got)

def main(argv):
    bad = total = 0
    for fam in [x for x in FAMILIES if not argv or x.__name__ in argv]:
        cases = list(fam())
        with ThreadPoolExecutor(min(24, os.cpu_count() or 4)) as ex:
            res = list(ex.map(one, cases))
        wrong = [(l, w) for l, w, _ in res if w]
        quiet = sum(1 for _, w, some in res if not w and some is False)
        total += len(res); bad += len(wrong)
        print("%-9s %5d cases, %5d must conclude nothing and do, %4d wrong" % (fam.__name__, len(res), quiet, len(wrong)))
        for kind, n in Counter(w.split(":")[0].split(" ")[0] for _, w in wrong).most_common(): print("            %s: %d" % (kind, n))
        for l, w in wrong[:6]: print("     %s: %s" % (l, w[:210]))
    os.rmdir(TMP)
    print("\n%d cases, %d seeds each, %d wrong" % (total, SEEDS, bad))
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
