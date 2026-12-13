"""lift.py: her units say each thing once (no row a row above it says, no rows that one row on their parent says, no
two rules that differ only in a constant and say the same sentence); CONTROLS: each of those is caught, and rules
that say different things are kept apart. Run: python3 -m pytest ontology/test_lift.py."""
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


UNIT = """catalog probe 1.
types (class deed).
bwd marks(deed, class).
bwd marking(deed, class).
marking(D, K) :- within(K, J), marks(D, J).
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
