"""audit.py: an image's ground events counted per rule, the variables that multiply, the pairs nothing ties. Run:
python3 -m pytest ontology/test_audit.py (or python3 ontology/test_audit.py)."""
import io
import itertools
import os
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit  # noqa: E402

DEEDS = [f"d{i}" for i in range(10)]
CLASSES = [f"k{i}" for i in range(8)]
LEVELS = ["low", "mid", "high"]


def image(root, members):
    """An image directory as metisc writes one: members/<member>/ground.wire with a header, then an E line an event."""
    for m, names in members.items():
        os.makedirs(os.path.join(root, "members", m))
        with open(os.path.join(root, "members", m, "ground.wire"), "w") as f:
            f.write(f"# metis ground-wire artifact — catalog {m} v1; GENERATED, do not edit.\nN 4 0\nB weight w\n")
            for n in names:
                f.write(f"E 0 -1 1 {n} ; c seen(x) 1 ; o done(x) 1 E fake\n")
            f.write("S not an event\n")
    return root


def director():
    free = [f"guess[D={d},K={k},L={l}]" for d, k, l in itertools.product(DEEDS, CLASSES, LEVELS)]      # 240: nothing tied
    applying = [(d, k) for i, d in enumerate(DEEDS) for k in (CLASSES[i % 8], CLASSES[(i + 3) % 8])]    # 20 pairs of 80
    tied = [f"act[D={d},K={k},L={l}]" for (d, k), l in itertools.product(applying, LEVELS)]            # 60: D and K tied
    return free + tied + ["start", "wake[K=ask(lights,r1)]", "wake[K=ask(air,[r1,r2])]"]


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = audit.main(list(argv))
    return code, out.getvalue(), err.getvalue()


def test_names():
    assert audit.split_name("start") == ("start", [])
    assert audit.split_name("act[D=d1,K=k2]") == ("act", [("D", "d1"), ("K", "k2")])
    assert audit.split_name("wake[K=ask(air,[r1,r2]),D=air]") == ("wake", [("K", "ask(air,[r1,r2])"), ("D", "air")])


def test_a_rule_whose_variables_nothing_ties_is_counted_and_flagged():
    with tempfile.TemporaryDirectory() as d:
        r = audit.audit_image(image(d, {"director": director(), "told": ["keep"]}))
        assert r["events"] == 304 and r["members"]["director"]["events"] == 303 and r["members"]["told"]["events"] == 1
        rules = r["members"]["director"]["rules"]
        g = rules["guess"]
        assert g["events"] == 240 and g["vars"] == {"D": 10, "K": 8, "L": 3} and g["fill"] == 1.0
        assert g["free"] == [["D", "K", 80], ["D", "L", 30], ["K", "L", 24]]
        a = rules["act"]                                      # CONTROL: the same variables, D tied to K by a table
        assert a["events"] == 60 and a["vars"] == {"D": 10, "K": 8, "L": 3} and a["fill"] == 0.25
        assert a["free"] == [["D", "L", 30], ["K", "L", 24]]  # D x K is not free; a level is free of both, as it is
        assert rules["start"] == {"events": 1, "vars": {}, "fill": 1.0, "free": []}
        assert rules["wake"]["events"] == 2 and rules["wake"]["vars"] == {"K": 2}     # a value with commas is one value
        # the thresholds: BIG over --events, FREE a free pair of --pair or more
        assert audit.flagged(r, 100, 64) == [("director", "guess", ["BIG", "FREE"])]
        assert audit.flagged(r, 50, 64) == [("director", "guess", ["BIG", "FREE"]), ("director", "act", ["BIG"])]
        assert audit.flagged(r, 1000, 30) == [("director", "guess", ["FREE"]), ("director", "act", ["FREE"])]
        assert audit.flagged(r, 1000, 81) == []               # CONTROL: nothing over either threshold


def test_the_table_the_strict_exit_and_before_and_after():
    with tempfile.TemporaryDirectory() as before, tempfile.TemporaryDirectory() as after:
        image(before, {"director": director()})
        cured = [n for n in director() if not n.startswith("guess[")]
        applying = {n[4:n.index(",L=")] for n in cured if n.startswith("act[")}
        cured += [f"guess[{p},L={l}]" for p in sorted(applying) for l in LEVELS]       # the guard: 240 -> 60
        image(after, {"director": cured})
        code, out, _ = run(before, "--events", "100")
        assert code == 0 and "303 ground events" in out
        assert "| `guess` | 240 | D 10 x K 8 x L 3 | 100% | D x K = 80 | BIG FREE |" in out
        assert "| `act` | 60 | D 10 x K 8 x L 3 | 25% | - | - |" in out
        code, _, err = run(before, "--events", "100", "--strict")
        assert code == 1 and "1 rule(s) flagged" in err
        code, out, _ = run(after, "--events", "100", "--strict")                       # CONTROL: the cured image passes
        assert code == 0 and "| `guess` | 60 | D 10 x K 8 x L 3 | 25% | - | - |" in out
        code, out, _ = run(after, "--against", before)
        assert code == 0 and "303 -> 123 ground events" in out
        assert "| `guess` | 240 | 60 | -180 | D 10 x K 8 x L 3 |" in out
        assert "`act`" not in out                             # CONTROL: a rule that did not change is not listed
        try:
            audit.audit_image(os.path.join(before, "members"))
            raise AssertionError("CONTROL: a directory that is no image was audited")
        except SystemExit as e:
            assert "not an image" in str(e)


if __name__ == "__main__":
    test_names()
    test_a_rule_whose_variables_nothing_ties_is_counted_and_flagged()
    test_the_table_the_strict_exit_and_before_and_after()
    print("ok")
