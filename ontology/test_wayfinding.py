"""Finding one's way: base/navigation's classes in the tree, the field's classes in it, and what behavior/wayfinding
concludes over an invented office and home (testdata/wayfinding/map.llp), read off the compiler's grounding.
Run: METISC=.. python3 -m pytest ontology/test_wayfinding.py"""
import glob
import os
import re
import shutil
import subprocess
import sys

import pytest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402  (where the compiler is)
import model  # noqa: E402

OUT = {"evacuates": "passage", "leads_out": "point", "flaw_inside_itself": "zone", "flaw_nowhere": "passage"}
ARROWS = {"from_cedar", "stairs_down", "lift_to_desk", "desk_to_garden", "garden_to_yard",
          "kitchen_to_hall", "living_to_hall", "hall_to_step"}


def said(tmp_path, extra="", gone=(), state="passable"):
    """→ {relation: its members} of the map with `extra` rows and without the rows `gone`, and the passages an
    event that reads $STATE is grounded for."""
    text = open(os.path.join(HERE, "testdata/wayfinding/map.llp")).read()
    for row in gone:
        assert row in text, row
        text = text.replace(row, "")
    shutil.copy(os.path.join(HERE, "behavior/wayfinding/wayfinding.llp"), tmp_path)
    (tmp_path / "map.llp").write_text(text + extra + "\n")
    probe = "namespace probe produce (dyn).\npred go : probe.\npred in_mill(point) : probe.\npred read(passage) : probe.\n"
    probe += "".join(f"pred got_{r}({t}) : probe.\n" for r, t in OUT.items()) + "stage act {\n"
    probe += "".join(f"  %% .\n  list_{r} [dyn] : $go * {r}(X) -o got_{r}(X).\n" for r in OUT)
    probe += "  %% .\n  list_mill [dyn] : $go * placed_in(P, mill) -o in_mill(P).\n"
    probe += f"  %% .\n  list_state [dyn] : $go * ${state}(T) -o read(T).\n}}\n"
    (tmp_path / "world.llp").write_text(
        'catalog wayfinding_test 1.\nlayers (dyn).\nstages (act).\ninclude "wayfinding.llp".\n'
        'include "map.llp".\n' + probe)
    r = subprocess.run([check.METISC, "--wire", str(tmp_path / "world.llp")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-600:] + r.stderr[-600:]
    got = {k: set() for k in [*OUT, "in_mill", "read"]}
    for name, x in re.findall(r" o (?:got_)?(\w+)\((\w+)\) 1", r.stdout):
        if name in got:
            got[name].add(x)
    return got


def test_an_escape_route_leads_to_an_exit_or_an_assembly_point(tmp_path):
    got = said(tmp_path)
    assert got["evacuates"] == ARROWS                       # not wrong_arrow: marked, and it leads nowhere
    assert "birch_door" not in got["leads_out"]             # a shared wall, and no passage back: no way out is claimed
    assert not got["flaw_inside_itself"] and not got["flaw_nowhere"]
    # CONTROL: the home's step is no exit: its arrows lead nowhere, and the office's are as they were
    got = said(tmp_path, gone=["ends_escape(front_step)."])
    assert got["evacuates"] == ARROWS - {"kitchen_to_hall", "living_to_hall", "hall_to_step"}


def test_a_passage_goes_one_way(tmp_path):
    # the yard leads into the garden only if somebody says so: with no exit at the yard, garden_to_yard leads nowhere
    got = said(tmp_path, gone=["ends_escape(yard_tree)."])
    assert "garden_to_yard" not in got["evacuates"] and "desk_to_garden" in got["evacuates"]


def test_a_ring_ends_and_the_flaws_fire(tmp_path):
    ring = said(tmp_path, "escape(hall_to_kitchen). escape(kitchen_to_living).")
    assert ring["evacuates"] == ARROWS | {"hall_to_kitchen", "kitchen_to_living"}
    assert said(tmp_path, "part_of(home, kitchen).")["flaw_inside_itself"] == {"home", "ground_floor", "kitchen"}
    got = said(tmp_path, "starts_at(lift_up, lift_l1).", gone=["starts_at(lift_up, lift_g)."])
    assert got["flaw_nowhere"] == {"lift_up"}
    with pytest.raises(AssertionError, match="2 rows of starts_at"):       # one start: a second is refused, not a flaw
        said(tmp_path, "starts_at(lift_up, lift_l1).")


def test_a_point_lies_in_each_place_its_zone_lies_in(tmp_path):
    assert said(tmp_path)["in_mill"] == {"desk", "lift_g", "lift_l1", "cedar_door", "garden_exit"}   # not birch's 214


def test_a_passage_state_is_one_of_three_and_each_passage_can_be_in_each(tmp_path):
    text = open(os.path.join(HERE, "behavior/wayfinding/wayfinding.llp")).read()
    assert "family passage_state(passage) (passable blocked unsure)." in text
    for state in ("passable", "blocked", "unsure"):
        assert {"lift_up", "stairs_up", "hall_to_step"} <= said(tmp_path, state=state)["read"]


def vocabulary():
    facts = {"class": set(), "property": set(), "sub_class": set()}
    for f in glob.glob(os.path.join(HERE, "*", "*", "facts.llp")):
        if os.path.basename(os.path.dirname(f)) != "nina" and "type class" not in open(f).read():
            for p, rows in model.facts_of(f).items():
                if p in facts:
                    facts[p] |= rows
    return facts


def above(facts, c):
    up, new = set(), {c}
    while new:
        new = {b for a, b in facts["sub_class"] if a in new} - up
        up |= new
    return up


def test_the_rooms_are_spaces_and_the_field_names_classes_of_the_tree():
    v = vocabulary()
    for c in ("room", "hallway", "lobby", "stairwell", "entrance", "toilet", "office"):
        assert "space" in above(v, c), c
    assert {"evacuation_point", "navigable_point", "place"} <= above(v, "exit_point")
    assert "space" not in above(v, "navigable_point")                       # CONTROL: a point is in a space and is none
    field = yaml.safe_load(open(os.path.join(HERE, "fields/wayfinding.yaml")))
    named = {e["class"] for e in field["entities"].values()} | set(field["classes"])
    assert {c for c in named if (c,) not in v["class"]} == set()
    links = [(n, t) for n, e in field["entities"].items() for x in e.get("links", {}).values() for t in (x if isinstance(x, list) else [x])]
    assert [x for x in links if x[1] not in field["entities"]] == []
    assert ("corridor",) not in v["class"] and ("personal_hygiene",) not in v["class"]   # one word each
