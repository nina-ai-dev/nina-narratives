"""What stands as it should not: policy/amiss/rows.llp is what fields/car-amiss.yaml gives, a row that is off is none of
hers, and the generator stops on a row that is on and that her rules have no sentence and no end for."""
import os
import sys

import pytest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools"))
import amiss as a  # noqa: E402

ROWS = yaml.safe_load(a.read(a.TABLE))["rows"]


def test_the_units_rows_are_what_the_table_gives():
    assert a.main(["--check"]) == 0
    text = a.render(ROWS, a.dangerous())
    on = [r for r in ROWS if r["on"]]
    assert text.count("amiss_in(") == sum(len(r["stands"]) * len(r["car"]) for r in on) > 0
    assert "window" not in text and "parked" not in text     # those rows are off


def test_a_table_that_moved_is_caught(tmp_path, monkeypatch, capsys):
    table = yaml.safe_load(a.read(a.TABLE))
    next(r for r in table["rows"] if r["on"])["on"] = False
    (tmp_path / "t.yaml").write_text(yaml.safe_dump(table))
    monkeypatch.setattr(a, "TABLE", str(tmp_path / "t.yaml"))
    assert a.main(["--check"]) == 1 and "is not what" in capsys.readouterr().out


def test_it_stops_on_what_has_no_sentence_and_no_end():
    with pytest.raises(ValueError, match="do not hold it dangerous"):
        a.render([dict(ROWS[0], on=True)], a.dangerous())
