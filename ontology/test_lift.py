"""lift.py: her units say each thing once (no row a row above it says, no rows that one row on their parent says, no
two rules that differ only in a constant and say the same sentence); CONTROLS: each of those is caught, and rules
that say different things are kept apart. Copies under other predicate names are found as one family; CONTROLS: a
variant with a premise of its own is not one of them, a predicate named like a class names none, and two rules alike
in form only are no copy. Run: python3 -m pytest ontology/test_lift.py."""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lift  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def test_her_units_say_each_thing_once():
    lines, n = lift.audit(HERE)
    assert (n["redundant"], n["lift"], n["rules"]) == (0, 0, 0), "\n".join(lines)



def test_rows_made_from_a_table_of_rulings_are_left_out_and_no_others():
    out = {os.path.relpath(p, HERE) for p in lift.units([HERE]) if lift.from_a_table(p)}
    assert out == {os.path.join("policy", "latch", "conditions.llp"), os.path.join("policy", "amiss", "rows.llp")}

UNIT = """catalog probe 1.
types (class deed).
bwd marks(deed, class).
bwd marking(deed, class).
marking(D, K) :- above(K, J), marks(D, J).
pred cmd(deed) : probe.
pred said(deed) : probe.
stage act {
  %% Done.
  one [dyn] : cmd(begin) -o said(begin).
  %% Done.
  two [dyn] : cmd(end) -o said(end).
  %% Begun.
  three [dyn] : cmd(pause) -o said(pause).
  %% Ended.
  four [dyn] : cmd(resume) -o said(resume).
}
"""


def probe(facts):
    d = tempfile.mkdtemp()
    shutil.copytree(os.path.join(HERE, "classes"), os.path.join(d, "classes"))
    os.makedirs(os.path.join(d, "probe"))
    open(os.path.join(d, "probe", "probe.llp"), "w").write(UNIT)
    open(os.path.join(d, "probe", "facts.llp"), "w").write("type deed {begin end pause resume set}.\n" + facts + "\n")
    try:
        return lift.audit(d)
    finally:
        shutil.rmtree(d)


def test_each_way_of_saying_a_thing_twice_is_caught():
    lines, n = probe("marks(begin, function). marks(begin, lighting).")              # lighting is a function
    assert n["redundant"] == 1 and any("redundant  marks(begin, lighting)" in l for l in lines), "\n".join(lines)
    lines, n = probe("marks(set, music). marks(set, viewing).")                        # play's two children
    assert n["lift"] == 1 and any("lift       marks(set, play)" in l for l in lines), "\n".join(lines)
    lines, n = probe("marks(end, rain). marks(end, sunshine). marks(end, frost). marks(end, heatwave).")
    assert n["near"] == 1 and any("would also say it of storm" in l for l in lines), "\n".join(lines)
    lines, n = probe("marks(begin, lighting).")                                         # CONTROL: once is once
    assert (n["redundant"], n["lift"], n["near"]) == (0, 0, 0)
    assert n["rules"] == 2 and n["kept"] == 2                                           # one, two: one sentence; three, four: two
    assert any("ONE SENTENCE" in l and "cmd(§deed)" in l for l in lines)


COPIES = """catalog probe 1.
types (class).
type side {warm humid cold}.
type switch {on off}.
pred got_warm(class) : probe.
pred got_humid(class) : probe.
pred got_cold(class) : probe.
pred heat(side, class) : probe.
pred damp(side, class) : probe.
pred chill(side, class) : probe.
pred unit_in(class, class) : probe.
pred power(switch, class) : probe.
pred heater_off(class) : probe.
pred opening(class) : probe.
pred advise(class) : probe.
pred noted(class) : probe.
pred cmd_a(class) : probe.
pred cmd_b(class) : probe.
pred said(class) : probe.
stage act {
  %% {R} is getting warm: start it?
  warm_start [dyn] : got_warm(R) * $heat(warm, R) * $unit_in(U, R) * $power(off, U) -o advise(R).
  %% {R} is getting warm; it runs.
  warm_running [dyn] : got_warm(R) * $heat(warm, R) * $unit_in(U, R) * $power(on, U) -o noted(R).
  %% {R} is getting humid: start it?
  humid_start [dyn] : got_humid(R) * $damp(humid, R) * $unit_in(U, R) * $power(off, U) -o advise(R).
  %% {R} is getting humid; it runs.
  humid_running [dyn] : got_humid(R) * $damp(humid, R) * $unit_in(U, R) * $power(on, U) -o noted(R).
  %% {R} is getting cold: the heater?
  cold_heat [dyn] : got_cold(R) * $chill(cold, R) * $unit_in(U, R) * $power(on, U) * $heater_off(U) -o advise(R).
  %% It opens.
  opens [dyn] : opening(R) -o noted(R).
  %% A.
  a [dyn] : cmd_a(R) -o said(R).
  %% B.
  b [dyn] : cmd_b(R) -o noted(R).
  %% A again.
  a2 [dyn] : cmd_a(R) * heater_off(R) -o said(R).
  %% B again.
  b2 [dyn] : cmd_b(R) * opening(R) -o noted(R).
}
"""


def test_copies_under_other_names_are_one_family():
    d = tempfile.mkdtemp()
    shutil.copytree(os.path.join(HERE, "classes"), os.path.join(d, "classes"))
    os.makedirs(os.path.join(d, "probe"))
    open(os.path.join(d, "probe", "probe.llp"), "w").write(COPIES)
    open(os.path.join(d, "probe", "facts.llp"), "w").write("% its facts: none\n")
    try:
        lines, n = lift.audit(d)
        fams = lift.copies(lift.read([d], set())[3], d)
    finally:
        shutil.rmtree(d)
    names = [set(f[1]) for f in fams]
    assert {"got_warm", "got_humid", "heat", "damp"} in [x & {"got_warm", "got_humid", "heat", "damp"} for x in names], "\n".join(lines)
    family = next(f for f in fams if "got_warm" in f[1])
    assert {"warm_start", "humid_start"} in [set(rr) for rr, _ in family[2]], "\n".join(lines)
    assert not any("got_cold" in f[1] or "chill" in f[1] for f in fams), "\n".join(lines)   # CONTROL: a premise of its own
    assert not any({"cmd_a", "cmd_b"} & set(f[1]) for f in fams), "\n".join(lines)            # CONTROL: alike in form only
    assert not any(l.lstrip().startswith("opens ") for l in lines), "\n".join(lines)          # CONTROL: opening(R) names no class
    assert n["copies"] >= 1


MARKS = """catalog probe 1.
types (class).
type mark {looked retrying}.
bwd opens(mark).
opens(looked). opens(retrying).
pred looked(class) : probe.
pred retrying(class) : probe.
pred over(class) : probe.
stage act {
  %% A look that was not over goes with it.
  looked_done [dyn] : looked(R) * $over(R) -o ().
  %% A look that was not over goes with it.
  retry_done [dyn] : retrying(R) * $over(R) -o ().
}
"""


def test_a_predicate_a_type_lists_is_no_constant():
    # her port lists names of her predicates in types (host_word, pursuit_mark: s-30d5fdc4 X3): two rules over two
    # such predicates are copies for another type, never rules that differ in a constant of the type (CONTROL: the
    # constants of a type are still told apart, test_each_way_of_saying_a_thing_twice_is_caught's one and two)
    d = tempfile.mkdtemp()
    shutil.copytree(os.path.join(HERE, "classes"), os.path.join(d, "classes"))
    os.makedirs(os.path.join(d, "probe"))
    open(os.path.join(d, "probe", "probe.llp"), "w").write(MARKS)
    try:
        lines, n = lift.audit(d)
    finally:
        shutil.rmtree(d)
    assert n["rules"] == 0 and not any("§mark" in l for l in lines), "\n".join(lines)
