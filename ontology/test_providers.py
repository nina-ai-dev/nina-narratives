"""providers.py: a plugin tied to the ontology passes; each way of being untied is named. Run: python3 -m pytest
ontology/test_providers.py (or python3 ontology/test_providers.py)."""
import os
import sys
import tempfile

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import providers  # noqa: E402

MAN = {"name": "lamp", "kind": "endpoints", "module": {"wasm": "x.wasm", "home": True, "tools": [
    {"name": "nina_home_do"}, {"name": "lamp_list"}, {"name": "lamp_set"}]}, "provides": {"home": {}}}
GOOD = {"tools": {"lamp_list": "read", "lamp_set": {"deed": "set", "class": "lighting"}},
        "readings": {"temperature": {"quality": "temperature", "sphere": "here"}, "battery": "own"},
        "provides": {"home": ["lighting"]}}


def run(adapter):
    with tempfile.TemporaryDirectory() as d:
        yaml.safe_dump(MAN, open(os.path.join(d, "plugin.yaml"), "w"))
        if adapter is not None:
            yaml.safe_dump(adapter, open(os.path.join(d, "ontology.yaml"), "w"))
        return [w for w, _ in providers.check(d, providers.ontology())[2]]


def test_tied_and_each_way_of_being_untied():
    assert run(GOOD) == []                                   # her own tool (nina_home_do) needs no entry
    assert run(None) == ["ontology.yaml"]                    # CONTROL: no adapter
    by = {"class": "lighting", "by": "action", "deeds": {"on": "begin", "off": "end", "dim": "set"}}
    assert run(dict(GOOD, tools={"lamp_list": "read", "lamp_set": by}, readings={"speed": {"of": "airing"}})) == []
    assert run(dict(GOOD, tools={"lamp_list": "read", "lamp_set": dict(by, deeds={"on": "open"})})) == ["tool lamp_set"]
    own = dict(by, deeds={"on": "begin", "timer": {"deed": "begin", "class": "timer"}})    # a value on its own class
    assert run(dict(GOOD, tools={"lamp_list": "read", "lamp_set": own})) == []
    assert run(dict(GOOD, tools={"lamp_list": "read", "lamp_set": dict(by, deeds={"t": {"deed": "pause", "class": "timer"}})})) == ["tool lamp_set"]
    assert run(dict(GOOD, readings={"speed": {"of": "fan"}})) == ["reading speed"]
    cases = {
        "tool lamp_set": dict(GOOD, tools={"lamp_list": "read"}),                                     # not named
        "tool lamp_set ": dict(GOOD, tools={"lamp_list": "read", "lamp_set": {"deed": "open", "class": "lighting"}}),  # open a light
        "tool lamp_set  ": dict(GOOD, tools={"lamp_list": "read", "lamp_set": {"deed": "set", "class": "lamp"}}),      # no such class
        "tool ghost": dict(GOOD, tools=dict(GOOD["tools"], ghost="read")),                            # not the module's
        "reading battery": dict(GOOD, readings={"battery": {"quality": "battery", "sphere": "here"}}),  # no such quality
        "readings": dict(GOOD, readings={}),
        "provides home": dict(GOOD, provides={}),
        "provides home ": dict(GOOD, provides={"home": ["appointment"]}),                              # not that skill's class
        "reading noise": dict(GOOD, readings={"noise": {"quality": "noise", "sphere": "here"}}),      # no way in yet
    }
    global MAN
    keep, MAN = MAN, dict(MAN, provides={"teleport": {}})
    assert run(dict(GOOD, provides={"teleport": ["lighting"]})) == ["provides teleport"]              # not one of her skills
    MAN = keep
    for want, adapter in cases.items():
        assert run(adapter) == [want.strip()], (want, run(adapter))


def test_a_host_tool_is_its_packages():
    """host: a tool her host calls (its package's readings and told), never a task's: only one its bridge names."""
    global MAN
    keep = MAN
    try:
        MAN = dict(MAN, module=dict(MAN["module"], package={"name": "lamp", "dir": "rules", "image": "image"},
                                     tools=MAN["module"]["tools"] + [{"name": "lamp_readings"}, {"name": "lamp_told"}]))
        bridge = {"readings": {"tool": "lamp_readings"}, "told": {"tool": "lamp_told"}}
        tools = dict(GOOD["tools"], lamp_readings="host", lamp_told="host")
        with tempfile.TemporaryDirectory() as d:
            yaml.safe_dump(MAN, open(os.path.join(d, "plugin.yaml"), "w"))
            yaml.safe_dump(dict(GOOD, tools=tools), open(os.path.join(d, "ontology.yaml"), "w"))
            os.makedirs(os.path.join(d, "rules"))
            yaml.safe_dump(bridge, open(os.path.join(d, "rules", "bridge.yaml"), "w"))
            assert [w for w, _ in providers.check(d, providers.ontology())[2]] == []
            yaml.safe_dump({"readings": {"tool": "lamp_readings"}}, open(os.path.join(d, "rules", "bridge.yaml"), "w"))
            assert [w for w, _ in providers.check(d, providers.ontology())[2]] == ["tool lamp_told"]  # CONTROL: not its bridge's
            os.remove(os.path.join(d, "rules", "bridge.yaml"))
            assert [w for w, _ in providers.check(d, providers.ontology())[2]] == ["tool lamp_readings", "tool lamp_told"]  # CONTROL: no package
    finally:
        MAN = keep


WATCH = {"read": "lamp_list", "time": "at", "yes_when": "held.disrupted", "variable": "disrupted",
         "edge": "ahead(disruption, outside)", "going": "leg"}


def test_a_thing_held_is_tied():
    """watch: (nina-live held/): its class, its read tool, its edge (an edge of the ontology on a class and a
    sphere) and what goes are the ontology's; CONTROLS: each way of being untied is named."""
    assert run(dict(GOOD, entities={"trip": {"class": "journey"}}, watch={"trip": WATCH})) == []
    assert run(dict(GOOD, watch={"journey": WATCH})) == []
    for bad in ({"read": "lamp_set"}, {"edge": "ahead(disruption)"}, {"edge": "befell(disruption, outside)"},
                {"edge": "ahead(tempest, outside)"}, {"edge": "ahead(disruption, moon)"}, {"going": "ride"},
                {"yes_when": ""}):
        assert run(dict(GOOD, watch={"journey": dict(WATCH, **bad)})) == ["watch journey"], bad
    assert run(dict(GOOD, watch={"teleport": WATCH})) == ["watch teleport"]


if __name__ == "__main__":
    test_tied_and_each_way_of_being_untied()
    test_a_thing_held_is_tied()
    print("ok")


def test_a_carriers_reads_are_its_members_levels():
    """A carrier's reads: names a level of the member's own manifest (devices/<member>/domain.yaml levels), and a
    level of the ontology's (high, low, fair): a level renamed in a member is caught here, not found silent at home.
    CONTROL: a name the member has not is a flaw."""
    import yaml
    root = os.path.dirname(os.path.abspath(__file__))
    table = yaml.safe_load(open(os.path.join(root, "provides.yaml")))

    def flaws(c):
        r = c.get("reads") or {}
        man = yaml.safe_load(open(os.path.join(root, "..", "devices", r["member"], "domain.yaml")))
        out = []
        for level in r:
            if level == "member":
                continue
            if level not in ("high", "low", "fair"):
                out.append("%s is no level" % level)
                continue
            for pred, name in r[level].items():
                if name not in ((man.get("levels") or {}).get(pred) or {}).get("names", []):
                    out.append("%s has no %s(%s)" % (r["member"], pred, name))
        return out

    read = [c for c in table["carriers"] if c.get("reads")]
    assert len(read) == 4
    for c in read:
        assert flaws(c) == [], (c["quality"], c["sphere"])
    bad = {"reads": {"member": "comfort", "high": {"heat": "hot"}, "medium": {}}}
    assert flaws(bad) == ["comfort has no heat(hot)", "medium is no level"]
