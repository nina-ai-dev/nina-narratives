"""The car's interlock: policy/latch/conditions.llp is what fields/car-conditions.yaml gives, the generator stops on
what her rules could only get wrong, and in the car's director no cell of the table that refuses lets a deed out."""
import os
import sys
from collections import Counter

import pytest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import conditions as c  # noqa: E402

DIRECTOR = os.path.join(os.path.dirname(HERE), "workspaces/car/domains/director/director.llp")
ROWS = yaml.safe_load(c.read(c.TABLE))["rows"]
OUT = {"go", "go_alone", "held", "doubt", "release", "release_always", "propose", "weigh"}   # a deed that is on its way


def test_the_units_facts_are_what_the_table_gives():
    assert c.read(c.OUT) == c.render(ROWS, c.states(), c.worded())
    assert c.main(["--check"]) == 0


def test_a_table_that_moved_is_caught(tmp_path, monkeypatch, capsys):
    table = yaml.safe_load(c.read(c.TABLE))
    table["rows"][0]["car"] = ["driving", "state_unknown"]
    (tmp_path / "t.yaml").write_text(yaml.safe_dump(table))
    monkeypatch.setattr(c, "TABLE", str(tmp_path / "t.yaml"))
    assert c.main(["--check"]) == 1 and "is not what" in capsys.readouterr().out


def test_every_state_stands_in_one_fact_for_each_deed_on_a_class():
    text = c.render(ROWS, c.states(), c.worded())
    for deed, cls in {(r["deed"], r["class"]) for r in ROWS}:
        for s in c.states():
            assert text.count(f"refuses({deed}, {cls}, {s}).") + text.count(f"admits({deed}, {cls}, {s}).") == 1
    asked = [{"deed": "open", "class": "window", "car": ["driving"], "gives": "asked_only"}]
    text = c.render(asked, c.states(), c.worded())
    assert "admits(open, window, driving)." in text and "unoffered(open, window, driving)." in text and "refuses(" not in text


def test_it_stops_on_what_her_rules_could_only_get_wrong():
    with pytest.raises(ValueError, match="speak of the class"):
        c.render([dict(ROWS[1], of=["trunk"])], c.states(), c.worded())
    with pytest.raises(ValueError, match="no word for it"):
        c.render([dict(ROWS[1], car=["parked"])], c.states(), c.worded())


def concluded(*atoms):
    import weights
    _, after = weights.sample(DIRECTOR, Counter([*atoms, "act"]), seed=1)
    return {a.replace(" ", "") for a, n in after.items() if n > 0}


@pytest.mark.skipif(not os.environ.get("METISC"), reason="needs METISC")
def test_in_the_cars_director_a_cell_that_refuses_lets_nothing_out_and_the_others_do():
    refused = {(r["deed"], r["class"], s) for r in ROWS for s in r["car"]}
    for deed, cls in sorted({(d, k) for d, k, _ in refused}):
        for s in c.states():
            for who in (["asker(owner)"], ["asker(member)"], ["asker(standing)", f"consented({deed},{cls})"]):
                got = concluded(f"asked({deed},{cls})", f"car({s})", *who)
                out = {a for a in got if a.split("(")[0] in OUT}
                if (deed, cls, s) in refused:
                    assert not out and f"turned_away({deed},{cls})" in got, (deed, cls, s, who, got)
                else:
                    assert out and not any(a.startswith(("latch_says", "turned_away")) for a in got), (deed, cls, s, who, got)
            # a yes that comes when the car is in another state, and an idea of her own
            for late in (f"release({deed},{cls})", f"release_always({deed},{cls})", f"idea({deed},{cls})"):
                got = {a for a in concluded(late, f"car({s})") if a.split("(")[0] in OUT}
                assert bool(got) != ((deed, cls, s) in refused) or late.startswith("idea"), (late, s, got)
                assert not (got and (deed, cls, s) in refused), (late, s, got)
