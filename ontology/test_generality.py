"""ontology/generality.py holds: the car's ledger is true today, and each kind of debt is caught when it is new."""
import copy, os, sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generality as g  # noqa: E402

DIRECTOR = os.path.join(os.path.dirname(HERE), "workspaces/car/domains/director/director.llp")


def book():
    return yaml.safe_load(open(os.path.join(HERE, "generality.yaml")))


def test_the_ledger_is_true_today():
    assert g.check(g.measure(DIRECTOR), book()) == []


def test_a_new_input_nothing_tells_is_caught():
    got = copy.deepcopy(g.measure(DIRECTOR))
    got["policy/faults"]["inputs"].append("fault_smell")
    got["policy/faults"]["args"]["fault_smell"] = ["car_system"]
    assert any("fault_smell is read and nothing is said to tell it" in b for b in g.check(got, book()))


def test_a_new_flag_about_the_world_is_caught():
    got = copy.deepcopy(g.measure(DIRECTOR))
    got["policy/latch"]["inputs"].append("boot_open")
    got["policy/latch"]["flags"].append("boot_open")
    b = book()
    b["debts"].setdefault("policy/latch", []).append("boot_open")
    assert any("boot_open is an input without an argument" in x for x in g.check(got, b))


def test_a_new_type_for_things_of_the_world_is_caught():
    got = copy.deepcopy(g.measure(DIRECTOR))
    got["policy/faults"]["types"].append("fault_part")
    assert any("type fault_part is its own" in x for x in g.check(got, book()))


def test_a_debt_that_is_paid_must_leave_the_ledger():
    b = book()
    b["debts"]["policy/later"] = ["trip_ended"]          # fed (feeders), and still listed as owed
    assert any("trip_ended is fed" in x for x in g.check(g.measure(DIRECTOR), b))
    b = book()
    b["debts"].setdefault("policy/faults", []).append("fault_gone_home")  # no input of the unit
    assert any("fault_gone_home, which is no input of it any more" in x for x in g.check(g.measure(DIRECTOR), b))


def test_code_of_a_units_own_needs_its_way_out():
    b = book()
    del b["feeders"]["later_wish"]["until"]
    assert any("later_wish is told by code of its own" in x for x in g.check(g.measure(DIRECTOR), b))


def test_the_fault_unit_has_no_vocabulary_of_parts_of_its_own():
    m = g.measure(DIRECTOR)["policy/faults"]
    assert "fault_part" not in m["types"] and "fault_set" not in m["types"]
    assert "policy/faults" not in (book().get("things") or {})
