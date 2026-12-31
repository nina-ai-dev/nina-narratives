#!/usr/bin/env python3
"""Generated tests of the ontology (nina-lead): every combination a domain can be given, against an oracle of its own.

The oracle reads only the knowledge (*/facts.llp) and says in Python what the README says must be concluded; the real
rules run with several seeds. Every deterministic case expects the same conclusion for each seed. The remedy
oracle checks each weighted selection against that cause’s independently derived candidates.

    METISC=... ontology/gen.py [agency own evidence causes clash foresee weigh remedy activity security authority pursuit]
"""
import itertools, multiprocessing, os, re, subprocess, sys, tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units  # noqa: E402  (where a unit is: ontology/units.py)

from weights import sample

HERE = os.path.dirname(os.path.abspath(__file__))
METISC = os.environ.get("METISC") or os.path.join(HERE, "../../perotheia-packages/metis-lang/src/metisc")
DOMAINS = "classes qualities evidence activity influence remedy agency meaning security authority pursuit".split()
SEEDS = 4
TMP = tempfile.mkdtemp(prefix="onto-gen-")

# ── the knowledge ──
TEXT = {d: re.sub(r"%.*", "", open(units.path(HERE, d, "facts.llp")).read()) for d in DOMAINS}
ALL = "\n".join(TEXT.values())
F = {}
for name, args in re.findall(r"(?:^|[\s.])(\w+)\(([\w, ]+)\)\.", ALL):
    F.setdefault(name, set()).add(tuple(a.strip() for a in args.split(",")))
TYPES = {n: b.split() for n, b in re.findall(r"type (\w+) \{([^}]*)\}", ALL)}
K, D, Q, L, S, R, O, P = (TYPES[t] for t in "class deed quality level sphere role origin daypart".split())
f = lambda n: F.get(n, set())

UP = {k: {k} for k in K}
for _ in K:
    for a, b in f("sub_class"):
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
    # every world compiled once (metispy, kept), each case a run of it: metisc --run compiled the whole ontology per
    # case (4 s by 2026-12-04), and the agency world's thousand cases outran CI's 30 minutes
    world_llp = Path(HERE) / ("sim" if world == "all" else os.path.join(units.at(HERE, world), "sim")) / "world.llp"
    if world == "all" or not os.environ.get("GEN_METISC"):
        return [sample(world_llp, Counter(atoms), seed=seed)[1] for seed in range(1, SEEDS + 1)]
    fd, path = tempfile.mkstemp(suffix=".llp", dir=TMP)
    with os.fdopen(fd, "w") as h:
        h.write('catalog gen 1.\nprovenance text "generated" "2026-12-01".\ninclude "world.llp".\n')
        h.write("".join("#init %s %d\n" % (a, n) for a, n in Counter(atoms).items()))
        h.write("#steps 60\n#seeds %d\n" % SEEDS)
    cwd = os.path.join(HERE, units.at(HERE, world), "sim")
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
        if (d,) in f("starts") and (k,) in f("device_kept"):
            # her begin reads the world (R13, abstract rooms): a class some device keeps is, here, exactly one of
            # going_on and still. Still, her idea is weighed as any; going on already, it is dropped (own_already).
            yield "her idea: %s a %s, still here" % (d, k), "agency", ["idea(%s)" % a, "still(%s,here)" % k], "propose suggest go held", want
            yield "her idea: %s a %s, going on here" % (d, k), "agency", ["idea(%s)" % a, "going_on(%s,here)" % k], "propose suggest go held", set()
            continue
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
        yield "%s is %s here, a %s is going on %s" % (q, l, k, s), "influence", ["why(%s,%s)" % (q, l), "looking(%s,%s)" % (q, l), "at(%s,%s)" % (k, s)], "cause carried", want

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
    """For each cause, one appropriate choice. One deed that helps two causes is offered once."""
    for (k, q, l), s in itertools.product(sorted(pushing), S):
        if not (s == "here" or (q, s, "here") in f("carries")):
            continue
        opposing = {("begin", j) for j, prop, level in pushing
                    if prop == q and "function" in UP[j] and (level, l) in opp and applying("begin", j)}
        easing = {(e, k) for e, j, prop in f("eases")
                  if prop == q and j in UP[k] and applying(e, k)}
        ends = "function" in UP[k] and applying("end", k)   # 40d9b17: a function that is the cause is ended (easer end)
        if ends:
            easing |= {("end", k)}
        for out in L + [None]:
            if s != "here" and out:
                continue
            occurrence = (set() if ends else opposing) | easing   # end_first: nothing begun against a cause ended
            transported = set()
            if s != "here":
                occurrence |= shields(q, s)
            elif (q, "outside", "here") in f("carries"):
                if out == l:
                    transported = opposing | shields(q, "outside")
                elif out and (q,) in f("airborne"):  # air drawn in brings only what travels with it (R11)
                    occurrence |= {("begin", j) for j, sp in f("draws") if sp == "outside" and applying("begin", j)}
            choices = [candidates for candidates in (occurrence, transported) if candidates]
            expected = {frozenset(outcome) for outcome in itertools.product(*choices)}
            question = [f"why({q},{l})", f"looking({q},{l})", f"at({k},{s})"]
            # what she would begin is there and not going (R13: her begin of a class a device keeps reads still)
            question += sorted({f"still({j},here)" for d, j in occurrence | transported
                                if (d,) in f("starts") and (j,) in f("device_kept")})
            if out:
                question.append(f"level_is({q},outside,{out})")
            yield (f"why is {q} {l}: a {k} {s}, outside {out}", "all", question, "propose suggest idea",
                   lambda got, expected=expected: check_ideas(got, expected))
    yield ("washing makes it humid and disturbs somebody resting", "all",
           ["why(humidity,high)", "looking(humidity,high)", "at(washing,here)", "joined(rest,washing,here)",
            "still(dehumidifying,here)"],
           "propose suggest idea", {"propose(begin,dehumidifying)", "propose(pause,washing)"})


def shields(quality, sphere):
    return {(e, j) for e, j, q, s in f("shields") if (q, s) == (quality, sphere) and applying(e, j)}


def check_ideas(got, expected):
    proposed = [re.fullmatch(r"(?:propose|suggest)\((\w+),(\w+)\)", atom) for atom in got]
    return all(proposed) and frozenset(m.groups() for m in proposed) in expected


def either(*outcomes):
    """A case that is chance by design: each seed concludes one of the outcomes named (sets of atoms), whichever."""
    ok = lambda got: any(got == set(o) for o in outcomes)
    ok.chance = True
    return ok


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
            # one entry for the supply, wanted for one of the two: which one is chance (the case is chance by design)
            yield "%s is short, a %s and a %s are coming" % (s, c, d), "activity", ["short(%s)" % s, "coming(%s)" % c, "coming(%s)" % d], "idea wanted_for", \
                either({"idea(add,entry)", "wanted_for(%s,%s)" % (s, c)}, {"idea(add,entry)", "wanted_for(%s,%s)" % (s, d)})

def security():
    """Her trust model: every demander asked with and without the person's own request; every channel's yes, always and
    no; the lapse; one yes for two questions; every audience and leave shared. The oracle reads security/facts.llp."""
    answers = {c for (c,) in f("answers")}
    gives, withheld = f("gives"), f("withheld")
    names = "release release_always drop ask_person not_theirs unanswered consented share_as not_hers sharing"
    pairs = [(d, k) for d, k in (("remove", "record"), ("publish", "document"), ("set", "document"), ("invite", "person"))
             if d in D and k in K]
    for (d, k), w in itertools.product(pairs, TYPES["demander"]):
        yield "%s asks before %s %s, a person asked for it" % (w, d, k), "security", \
            ["confirm_asked(%s,%s,%s)" % (d, k, w), "requested(%s,%s)" % (d, k)], names, {"release(%s,%s)" % (d, k)}
        yield "%s asks before %s %s, nobody asked" % (w, d, k), "security", \
            ["confirm_asked(%s,%s,%s)" % (d, k, w)], names, {"ask_person(%s,%s,%s)" % (d, k, w)}
        asked = "ask_person(%s,%s,%s)" % (d, k, w)
        for c in TYPES["via"]:
            heard = c in answers
            yes = ({"consented(%s,%s)" if w == "rules" else "release(%s,%s)"} if heard else set())
            want = {x % (d, k) for x in yes} if heard else {asked, "not_theirs(%s,%s,%s)" % (d, k, c)}
            yield "a yes from %s to %s, %s %s" % (c, w, d, k), "security", [asked, "confirm_given(%s,%s,%s)" % (d, k, c)], names, want
            always = "consented(%s,%s)" if w == "rules" else "release_always(%s,%s)"   # her rules keep no "always"
            want = {always % (d, k)} if heard else {asked, "not_theirs(%s,%s,%s)" % (d, k, c)}
            yield "an always from %s to %s, %s %s" % (c, w, d, k), "security", [asked, "confirm_always(%s,%s,%s)" % (d, k, c)], names, want
            want = {"drop(%s,%s)" % (d, k)} if heard else {asked, "not_theirs(%s,%s,%s)" % (d, k, c)}
            yield "a no from %s to %s, %s %s" % (c, w, d, k), "security", [asked, "confirm_refused(%s,%s,%s)" % (d, k, c)], names, want
        yield "nobody answers %s, %s %s" % (w, d, k), "security", [asked, "confirm_lapsed(%s,%s)" % (d, k)], names, \
            {"drop(%s,%s)" % (d, k), "unanswered(%s,%s)" % (d, k)}
        if w != "rules":  # one yes, one deed: two questions, one answer, one release; the other still waits
            yield "one yes for two questions to %s, %s %s" % (w, d, k), "security", [asked, asked, "confirm_given(%s,%s,room)" % (d, k)], \
                names, {"release(%s,%s)" % (d, k), asked}
    for a, g in itertools.product(TYPES["audience"], TYPES["grant"]):
        want = {"share_as(%s,%s)" % (a, g)} if (a, g) in gives else {"not_hers(%s,%s)" % (a, g)} if (a, g) in withheld \
            else {"sharing(%s,%s)" % (a, g)}
        yield "sharing %s with %s" % (g, a), "security", ["sharing(%s,%s)" % (a, g)], names, want

def authority():
    """Who may say yes, where she tells people apart (ontology/policy/authority: its world leaves security's five rules
    that let a yes through out): every person's role with every channel's yes and always to every demander, with and
    without the role told; a no from anyone; a call held for a deed somebody asked for themselves, for every role and
    for none. The oracle reads agency's may, free and barred and this unit's keeps_always and this_once."""
    answers = {c for (c,) in f("answers")}
    people = sorted(r for (r,) in f("people_role"))
    keeps = {r for (r,) in f("keeps_always")}
    names = "release release_always drop ask_person not_theirs unanswered consented confirm_given confirm_always"
    pairs = [(d, k) for d, k in (("open", "opening"), ("pause", "play"), ("open", "closure"), ("publish", "document"),
                                 ("remove", "record"), ("tune", "mood")) if d in D and k in K and applying(d, k)]
    assert len(pairs) == 6 and people == ["guest", "member", "owner"]
    for (d, k), w in itertools.product(pairs, TYPES["demander"]):
        a = "%s,%s" % (d, k)
        asked = "ask_person(%s,%s)" % (a, w)
        yes = "consented(%s)" % a if w == "rules" else "release(%s)" % a
        for c in TYPES["via"]:
            heard = c in answers
            waits = {asked, "not_theirs(%s,%s)" % (a, c)}
            for r in people:
                theirs = allowed(r, d) and not barred(r, d)
                assert theirs != barred(r, d), (r, d)
                told = [asked, "answerer(%s,%s)" % (a, r)]
                yield "a %s's yes from %s to %s, %s %s" % (r, c, w, d, k), "authority", told + ["confirm_given(%s,%s)" % (a, c)], names, \
                    {yes} if heard and theirs else waits
                kept = yes if w == "rules" or r not in keeps else "release_always(%s)" % a
                yield "a %s's always from %s to %s, %s %s" % (r, c, w, d, k), "authority", told + ["confirm_always(%s,%s)" % (a, c)], names, \
                    {kept} if heard and theirs else waits
                yield "a %s's no from %s to %s, %s %s" % (r, c, w, d, k), "authority", told + ["confirm_refused(%s,%s)" % (a, c)], names, \
                    {"drop(%s)" % a} if heard else waits
            # the role told with ANOTHER question's answer is not this one's: as with no role told at all
            od, ok = pairs[(pairs.index((d, k)) + 1) % len(pairs)]
            yield "a yes from %s to %s, the owner's role told for %s %s, %s %s" % (c, w, od, ok, d, k), "authority", \
                [asked, "confirm_given(%s,%s)" % (a, c), "answerer(%s,%s,owner)" % (od, ok)], names, \
                {asked, "confirm_given(%s,%s)" % (a, c)} if heard else waits
            # no role told: a yes from where a person answers is left as it came and lets nothing through
            yield "a yes from %s to %s with no role told, %s %s" % (c, w, d, k), "authority", [asked, "confirm_given(%s,%s)" % (a, c)], names, \
                {asked, "confirm_given(%s,%s)" % (a, c)} if heard else waits
            yield "an always from %s to %s with no role told, %s %s" % (c, w, d, k), "authority", [asked, "confirm_always(%s,%s)" % (a, c)], names, \
                {asked, "confirm_always(%s,%s)" % (a, c)} if heard else waits
        held = ["confirm_asked(%s,%s)" % (a, w), "requested(%s)" % a]
        for r in people:
            yield "%s holds a call a %s asked for, %s %s" % (w, r, d, k), "authority", held + ["asker(%s)" % r], names, \
                {"release(%s)" % a} if allowed(r, d) and not barred(r, d) else {asked}
        yield "%s holds a call somebody asked for, no role told, %s %s" % (w, d, k), "authority", held, names, {asked}

def pursuit():
    """The recursion: each aim taken up; every budget and patience left with every gain and with none; the base case
    whatever else the round brought. The oracle reads pursuit/facts.llp (after, grants, bears, counts). The budget and
    the patience are one token each, counted in place (the unit normalised, 2026-12-14): what is left is the same
    atom changed, a round that counts for nothing leaves them as they were, and a pursuit that is over takes them."""
    after, grants, bears = (dict(F.get(n, ())) for n in ("after", "grants", "bears"))
    counts = {g for (g,) in F.get("counts", ())}
    names = "pursuing satisfied go_on given_up awaits budget patience"
    q, hi = "humidity", "high"
    for a in TYPES["aim"]:
        p = "(%s,%s,%s" % (a, q, "fair" if a == "wish" else hi)
        open_, read = "pursuing%s)" % p, "level_is(%s,here,%s)" % (q, hi)
        yield "a %s taken up" % a, "pursuit", ["pursue%s)" % p, read], names, \
            {open_, "budget%s,%s)" % (p, grants[a]), "patience%s,%s)" % (p, bears[a])}
        for b, pt in itertools.product(TYPES["left"], ("zero", "one", "two")):
            base = [open_, "budget%s,%s)" % (p, b), "patience%s,%s)" % (p, pt), "round%s)" % p]
            for g in [None] + TYPES["gain"]:
                atoms = base + [read] + (["gained%s,%s)" % (p, g)] if g else [])
                if g and g not in counts:
                    want = {open_, "awaits%s)" % p, "budget%s,%s)" % (p, b), "patience%s,%s)" % (p, pt)}
                elif b == "zero":
                    want = {"given_up%s,spent)" % p}
                elif g:
                    want = {open_, "go_on%s)" % p, "budget%s,%s)" % (p, after[b]), "patience%s,%s)" % (p, bears[a])}
                elif pt == "zero":
                    want = {"given_up%s,stuck)" % p}
                else:
                    want = {open_, "go_on%s)" % p, "budget%s,%s)" % (p, after[b]), "patience%s,%s)" % (p, after[pt])}
                yield "a %s's round: budget %s, patience %s, gained %s" % (a, b, pt, g or "nothing"), "pursuit", atoms, names, want
            if a == "wish":  # the base case: read as wanted, whatever is left and whatever the round brought
                yield "a wish reached: budget %s, patience %s" % (b, pt), "pursuit", \
                    base + ["level_is(%s,here,fair)" % q, "gained%s,moved)" % p], names, {"satisfied%s)" % p}
            else:  # ... and for a question: her influence rules find the cause in the same beat
                yield "a question explained: budget %s, patience %s" % (b, pt), "pursuit", \
                    base + [read, "why(%s,%s)" % (q, hi), "looking(%s,%s)" % (q, hi), "at(cooking,here)"], names, {"satisfied%s)" % p}

FAMILIES = [agency, own, evidence, causes, clash, foresee, weigh, remedy, activity, security, authority, pursuit]

def one(case, weighted=False):
    label, world, atoms, names, want = case
    try:
        seen = conclusions(run(world, atoms), set(names.split()))
    except Exception as e:
        return label, "ERROR %s" % str(e)[:160], False
    if not weighted and not getattr(want, "chance", False) and len(set(seen)) > 1:
        return label, "CHANCE: " + " | ".join(sorted({" ".join(sorted(a for a, _ in x)) or "nothing" for x in seen})), None
    for seed, result in enumerate(seen, 1):
        got = {a for a, _ in result}
        if any(n > 1 for _, n in result):
            return label, f"TWICE (seed {seed}): {sorted(result)}", False
        good = want(got) if callable(want) else got == want
        if not good:
            expected = "" if callable(want) else f", want {sorted(want) or 'nothing'}"
            return label, f"seed {seed}: got {sorted(got) or 'nothing'}{expected}", bool(got)
    return label, None, any(seen)


CASES = []  # the family being run: read by index in the forked processes (a case's oracle is a function: not sent)


def nth(i, weighted):
    return one(CASES[i], weighted)


def spread(cases, weighted=False):
    """Each case in a process of its own core, answers in the cases' order. A case is a run of its own from its atoms
    and its seeds, so which process runs it changes nothing. GEN_JOBS: how many (1: here, one after another)."""
    n = int(os.environ.get("GEN_JOBS") or min(8, len(os.sched_getaffinity(0))))
    if n < 2 or len(cases) < 2 * n:
        return [one(case, weighted) for case in cases]
    CASES[:] = cases
    first = one(cases[0], weighted)  # its world compiled here once, and inherited
    with multiprocessing.get_context("fork").Pool(n) as pool:
        return [first] + pool.starmap(nth, [(i, weighted) for i in range(1, len(cases))], chunksize=4)


def main(argv):
    bad = total = 0
    for fam in [x for x in FAMILIES if not argv or x.__name__ in argv]:
        cases = list(fam())
        if fam is remedy:
            res = spread(cases, weighted=True)
        elif not os.environ.get("GEN_METISC"):  # processes, each with its program kept: threads only fight over the GIL
            res = spread(cases)
        else:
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
