"""The fields (ontology/fields/*.yaml): every class a field names is a class of the united vocabulary, and every link
names an entity of the same field. Run: python3 -m pytest ontology/test_fields.py"""
import glob
import os

import pytest
import yaml

from test_wayfinding import vocabulary, above

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = sorted(glob.glob(os.path.join(HERE, "fields", "*.yaml")))


def named(field):
    entities = field.get("entities") or {}
    return {e["class"] for e in entities.values() if isinstance(e, dict) and "class" in e} | set(field.get("classes") or [])


@pytest.mark.parametrize("path", FIELDS, ids=[os.path.basename(p) for p in FIELDS])
def test_a_field_names_classes_of_the_tree(path):
    v = vocabulary()
    assert {c for c in named(yaml.safe_load(open(path))) if (c,) not in v["class"]} == set()


def test_the_visitors_signature():
    v, path = vocabulary(), os.path.join(HERE, "fields", "visitor-consent.yaml")
    f = yaml.safe_load(open(path))
    links = [(n, t) for n, e in f["entities"].items() for x in e.get("links", {}).values() for t in (x if isinstance(x, list) else [x])]
    assert [x for x in links if x[1] not in f["entities"]] == []
    assert "record" in above(v, "signature") and "document" not in above(v, "signature")
    assert "data_processing_record" in above(v, "consent_record") and "human_subject" in above(v, "visitor")
    assert "person" not in named(f)                                     # a visitor, as DPV names one: no other person
    # CONTROL: a class nobody declared is caught
    assert ("visitor_badge",) not in v["class"]


def test_the_home_kitchens_terms():
    """The kitchen (s-e9fa3bef): what is in is food in a store (a place), at a level of a home's words; the person's
    report of it is a mild set on a supply; a kept recipe forgotten is lasting, as any record removed."""
    v = vocabulary()
    f = yaml.safe_load(open(os.path.join(HERE, "fields", "provisioning.yaml")))
    e, ops = f["entities"], f["operations"]
    assert f["values"]["level"] == ["plenty", "some", "low", "out"]                 # no number, no "unknown"
    assert "supply" in above(v, e["food_item"]["class"]) and "place" in above(v, e["store"]["class"])
    assert e["food_item"]["links"]["kept_in"] == "store"
    assert ops["note_level"] == {"deed": "set", "class": "supply"}
    facts = open(os.path.join(HERE, "behavior", "activity", "facts.llp")).read()
    assert "applies(set, supply). mild(set, supply)." in facts
    assert "lasting(remove, record)" in facts and ops["forget_recipe"] == {"deed": "remove", "class": "record"}
    # CONTROLS: a shop is no store of a home's (store in her vocabulary is a business), and buying is no operation
    assert "place" not in above(v, "store")
    assert not [o for o in ops if "buy" in o or "order" in o.split("_")]
