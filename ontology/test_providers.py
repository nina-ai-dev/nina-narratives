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
    assert run(dict(GOOD, readings={"speed": {"of": "rotor"}})) == ["reading speed"]         # no class anywhere
    cases = {
        "tool lamp_set": dict(GOOD, tools={"lamp_list": "read"}),                                     # not named
        "tool lamp_set ": dict(GOOD, tools={"lamp_list": "read", "lamp_set": {"deed": "open", "class": "lighting"}}),  # open a light
        "tool lamp_set  ": dict(GOOD, tools={"lamp_list": "read", "lamp_set": {"deed": "set", "class": "lampion"}}),   # no such class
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


def test_a_class_of_the_united_vocabulary_is_judged_as_one_of_hers():
    """Any class of the united vocabulary may be named: it is judged as what it serves (a luminaire: lighting), else as the nearest
    class of hers above it (a bus stop: stop; a thermostat: device). The deed must apply to what it is judged as."""
    o = providers.ontology()
    assert (o["judged"]["luminaire"], o["judged"]["ceiling_fan"], o["judged"]["bus_stop"], o["judged"]["thermostat"]) == \
        ("lighting", "airing", "stop", "device")
    lum = dict(GOOD, tools={"lamp_list": {"read": "luminaire"}, "lamp_set": {"deed": "set", "class": "luminaire"}},
               entities={"bulb": {"class": "luminaire"}}, readings={"speed": {"of": "ceiling_fan"}}, provides={"home": ["luminaire"]})
    assert run(lum) == []
    assert run(dict(lum, tools=dict(lum["tools"], lamp_set={"deed": "open", "class": "luminaire"}))) == ["tool lamp_set"]   # CONTROL: open a light
    assert run(dict(lum, tools=dict(lum["tools"], lamp_set={"deed": "set", "class": "thermostat"}))) == ["tool lamp_set"]   # CONTROL: a device as such takes no deed
    assert run(dict(lum, provides={"home": ["bus_stop"]})) == ["provides home"]                # CONTROL: judged as stop, not the home's
    assert run(dict(lum, classes={"luminaire": "lighting"})) == ["class luminaire"]             # CONTROL: the vocabulary's name is not taken again
    assert run(dict(lum, classes={"strip": "luminaire"},                                        # its own kind under a vocabulary class
                    tools=dict(lum["tools"], lamp_set={"deed": "set", "class": "strip"}))) == []
    with tempfile.TemporaryDirectory() as d:
        yaml.safe_dump(MAN, open(os.path.join(d, "plugin.yaml"), "w"))
        yaml.safe_dump(lum, open(os.path.join(d, "ontology.yaml"), "w"))
        assert providers.judged_as(d, o) == [("ceiling_fan", "airing"), ("luminaire", "lighting")]


def test_her_skills_table_is_whole_and_a_skill_reads_as_an_interface():
    o = providers.ontology()
    assert providers.table_flaws(o) == []
    home = providers.interface(o, "home")
    assert any(l.startswith("  class     lighting") and "begin" in l and "vocabulary classes" in l for l in home)
    assert any(l.startswith("  reads in  temperature here") for l in home)
    assert not any("food" in l for l in home) and any("reads in  food" in l for l in providers.interface(o, "provisioning"))
    bad = dict(o, provides=dict(o["provides"], carriers=[{"quality": "temperature", "sphere": "here"}]),      # CONTROL: a row of no skill
               skills=dict(o["skills"], home=dict(o["skills"]["home"], classes=["luminaire"], deeds=[["open", "lighting"]])))
    assert len(providers.table_flaws(bad)) == 3


def test_a_plugins_own_class_is_under_one_of_hers():
    """classes: {NAME: PARENT}: a device kind of the plugin's own (a diffuser's scenting), a deed on it judged as on its
    parent; never a name of hers again, never under a class she lacks, never a deed its parent does not take."""
    by = {"class": "function", "by": "action", "deeds": {"on": {"deed": "begin", "class": "scenting"},
                                                         "level": {"deed": "set", "class": "scenting"}}}
    mine = dict(GOOD, classes={"scenting": "function"}, tools={"lamp_list": "read", "lamp_set": by})
    assert run(mine) == []
    assert run(dict(mine, classes={})) == ["tool lamp_set", "tool lamp_set"]                       # CONTROL: not declared
    assert run(dict(mine, classes={"scenting": "fragrance"})) == ["class scenting", "tool lamp_set", "tool lamp_set"]
    assert run(dict(mine, classes={"scenting": "function", "lighting": "function"})) == ["class lighting"]  # hers already
    assert run(dict(mine, classes={"scenting": "function", "Bad Name": "function"})) == ["class Bad Name"]
    opened = dict(by, deeds={"on": {"deed": "open", "class": "scenting"}})                         # open is not a function's
    assert run(dict(mine, tools={"lamp_list": "read", "lamp_set": opened})) == ["tool lamp_set"]
    assert run(dict(mine, entities={"diffuser": {"class": "scenting"}})) == []                     # an entity of it


def test_a_host_tool_is_its_packages():
    """host: a tool her host calls (its package's readings and told), never a task's: only one its host.yaml names."""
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
            yaml.safe_dump(bridge, open(os.path.join(d, "rules", "host.yaml"), "w"))
            assert [w for w, _ in providers.check(d, providers.ontology())[2]] == []
            yaml.safe_dump({"readings": {"tool": "lamp_readings"}}, open(os.path.join(d, "rules", "host.yaml"), "w"))
            assert [w for w, _ in providers.check(d, providers.ontology())[2]] == ["tool lamp_told"]  # CONTROL: not its package's
            os.remove(os.path.join(d, "rules", "host.yaml"))
            assert [w for w, _ in providers.check(d, providers.ontology())[2]] == ["tool lamp_readings", "tool lamp_told"]  # CONTROL: no package
    finally:
        MAN = keep


WATCH = {"read": "lamp_list", "time": "at", "yes_when": "held.disrupted", "variable": "disrupted",
         "edge": "ahead(disruption, outside)", "going": "leg"}


def test_a_read_may_name_its_class():
    """{read: CLASS}: a read tool that says what it reads (what her tasks can read, told her voice); bare read stays."""
    assert run(dict(GOOD, tools={"lamp_list": {"read": "lighting"}, "lamp_set": GOOD["tools"]["lamp_set"]})) == []
    assert run(GOOD) == []                                                                       # CONTROL: bare read
    for bad in ({"read": "lampion"}, {"read": "lighting", "deed": "set"}, {"read": None}):
        assert run(dict(GOOD, tools={"lamp_list": bad, "lamp_set": GOOD["tools"]["lamp_set"]})) == ["tool lamp_list"], bad
    held = {"journey": dict(WATCH)}
    w = run(dict(GOOD, tools={"lamp_list": {"read": "lighting"}, "lamp_set": GOOD["tools"]["lamp_set"]}, watch=held))
    assert not [x for x in w if x.startswith("watch")], w                                        # a class read is a read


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



def test_a_stock_is_a_supplys():
    """stock: a supply's stock, its read tool's answer's list of what runs low (provides.yaml stocks:)."""
    o = providers.ontology()
    assert "food" in o["supplies"]
    stock = {"food": {"read": "lamp_list", "short": "short"}}

    def runo(adapter, o=o):
        with tempfile.TemporaryDirectory() as d:
            yaml.safe_dump(MAN, open(os.path.join(d, "plugin.yaml"), "w"))
            yaml.safe_dump(adapter, open(os.path.join(d, "ontology.yaml"), "w"))
            return [(w, why) for w, why in providers.check(d, o)[2]]

    assert runo(dict(GOOD, stock=stock)) == []
    below = dict(o, classes=o["classes"] | {"snack"}, above=dict(o["above"], snack={"food", "supply"}))
    assert runo(dict(GOOD, stock={"snack": stock["food"]}), below) == []            # a class below a row's supply
    cases = {   # CONTROLS: each way of being wrong, named
        "not in the ontology": {"crumbs": stock["food"]},
        "no stocks: row's supply": {"cleaner": stock["food"]},                       # a supply, read by nobody's row
        "no stocks: row's supply ": {"lighting": stock["food"]},                     # not a supply at all
        "not one of its read tools": {"food": {"read": "lamp_set", "short": "short"}},  # a deed
        "not one of its read tools ": {"food": {"read": "lamp_gone", "short": "short"}},
        "not a field": {"food": {"read": "lamp_list"}},
        "not a field ": {"food": {"read": "lamp_list", "short": "products below.min"}},
        "not read nor short": {"food": dict(stock["food"], low="short")},
        "{read: TOOL": {"food": "lamp_list"},
    }
    for want, st in cases.items():
        got = runo(dict(GOOD, stock=st))
        assert len(got) == 1 and want.strip() in got[0][1] and got[0][0].startswith("stock"), (want, got)
    assert [w for w, _ in runo(dict(GOOD, stock=["food"]))] == ["stock"]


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



def test_a_coming_is_a_plans():
    """coming: what is planned, so coming today: a plans: row's class, its read tool, its list and day fields."""
    o = providers.ontology()
    assert "cooking" in o["planned"]
    ok = {"read": "lamp_list", "list": "meals", "day": "date", "title": "title", "args": {"from": "$today", "days": 1}}

    def runo(adapter, o=o):
        with tempfile.TemporaryDirectory() as d:
            yaml.safe_dump(MAN, open(os.path.join(d, "plugin.yaml"), "w"))
            yaml.safe_dump(adapter, open(os.path.join(d, "ontology.yaml"), "w"))
            return [(w, why) for w, why in providers.check(d, o)[2]]

    assert runo(dict(GOOD, coming={"cooking": ok})) == []
    no_args = {k: v for k, v in ok.items() if k not in ("args", "title")}
    assert runo(dict(GOOD, coming={"cooking": no_args})) == []                         # title, args are optional
    below = dict(o, classes=o["classes"] | {"baking"}, above=dict(o["above"], baking={"cooking"}))
    assert runo(dict(GOOD, coming={"baking": ok}), below) == []                         # a class below a row's
    cases = {   # CONTROLS: each way of being wrong, named
        "not in the ontology": {"feast": ok},
        "no plans: row's class": {"food": ok},                                          # a class, no plans: row
        "not one of its read tools": {"cooking": dict(ok, read="lamp_set")},            # a deed
        "list None is not a field": {"cooking": no_args | {"list": None}},
        "day 'meal.date' is not a field": {"cooking": dict(ok, day="meal.date")},
        "none of her host's": {"cooking": dict(ok, args={"from": "$tomorrow"})},
        "is not a plain value": {"cooking": dict(ok, args={"from": ["2026-12-10"]})},
        "args 'today' is not a map": {"cooking": dict(ok, args="today")},
        "not read, list, day, title nor args": {"cooking": dict(ok, when="today")},
        "title 'recipe.name' is not a field": {"cooking": dict(ok, title="recipe.name")},
        "title 3 is not a field": {"cooking": dict(ok, title=3)},
        "{read: TOOL": {"cooking": "lamp_list"},
    }
    for want, c in cases.items():
        got = runo(dict(GOOD, coming=c))
        assert len(got) == 1 and want in got[0][1] and got[0][0].startswith("coming"), (want, got)
    assert [w for w, _ in runo(dict(GOOD, coming=["cooking"]))] == ["coming"]


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
    print("ok")


def judged_by_her_table():
    """{class: what her table classes/above.tsv judges it as}, read as nina-live's classOf reads it (core/judged.go:
    what it serves first, else what is above it; a row of two says nothing)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
    import cut
    here = os.path.dirname(os.path.abspath(__file__))
    t = cut.table(open(os.path.join(here, 'classes', 'above.tsv')).read())
    return {c: cut.judged(up, sv) for c, (up, sv) in t.items()}


def test_has_consumer_kinds_are_judged_as_her_classes():
    """HA alignment slice 8: Home Assistant's consumer kinds in the vocabulary, each judged as one class of hers. Two
    unrelated kinds: a speaker serves music (nearer than its equipment's play), a robot vacuum cleaning; a garage door
    is a door. CONTROLS: a heat pump serves heating and cooling in no order, and a gas valve is both a closure and a
    device: neither is judged, and a deed naming one must say which."""
    j = judged_by_her_table()
    want = {'speaker': 'music', 'robot_vacuum': 'cleaning', 'garage_door': 'door', 'curtain': 'shading',
            'television': 'viewing', 'dehumidifier': 'dehumidifying', 'smart_plug': 'function',
            'audio_visual_equipment': 'play'}
    assert {k: j.get(k) for k in want} == want
    assert j['heat_pump'] is None and j['gas_valve'] is None, (j['heat_pump'], j['gas_valve'])
    # CONTROL: a purifier draws no outside air and a doorbell is a sign: neither is judged as a class of hers
    assert j['air_purifier'] == 'device' and j['doorbell'] == 'device', (j['air_purifier'], j['doorbell'])
    # the kinds whose class comes in a later slice are not in the vocabulary yet
    assert not {'lawn_mower', 'siren', 'alarm_panel', 'security_camera'} & set(j)


def test_an_adapter_that_is_its_port_is_checked_as_one():
    """A plugin whose adapter is its port (port.rows in place of ontology.yaml; nina-live plugin-writing 4d) is tied
    when its port names each of its module's own tools and gives each skill it provides its classes: here the port
    fixture of ontology/testdata/adapters/tuya. CONTROLS: a tool its port does not name, and a skill it gives no class,
    are each found; and with neither file, the plugin is untied as before."""
    import shutil
    tuya = os.path.join(os.path.dirname(os.path.abspath(__file__)), "testdata", "adapters", "tuya")
    man = {"name": "tuya", "kind": "endpoints", "module": {"wasm": "x.wasm", "tools": [
        {"name": n} for n in ("tuya_control", "lamp_dim", "tuya_devices", "docs_read")]}, "provides": {"home": {}}}

    def found(change=None):
        with tempfile.TemporaryDirectory() as d:
            m = yaml.safe_load(yaml.safe_dump(man))
            if change:
                change(m)
            yaml.safe_dump(m, open(os.path.join(d, "plugin.yaml"), "w"))
            shutil.copy(os.path.join(tuya, "port.rows"), d)
            return [w for w, _ in providers.check(d, providers.ontology())[2]]

    assert found() == []
    assert found(lambda m: m["module"]["tools"].append({"name": "tuya_scenes"})) == ["tool tuya_scenes"]
    assert found(lambda m: m["provides"].update(desk={})) == ["provides desk"]


def test_another_compositions_skills_table_replaces_hers(capsys):
    """--provides FILE: the car's own skills and carriers (s-6cc9d47a) in place of provides.yaml, in the same form;
    the classes stay the one ontology's. CONTROL: her own table has the skill, the other one not; a missing file is
    refused."""
    with tempfile.TemporaryDirectory() as d:
        car = os.path.join(d, "car-provides.yaml")
        with open(car, "w") as fh:
            yaml.safe_dump({"skills": {"car_cabin": {"classes": ["cooling", "heating"], "port": "the car's cabin port"}}}, fh)
        o = providers.ontology(table=car)
        assert sorted(o["skills"]) == ["car_cabin"] and providers.table_flaws(o) == []
        assert "home" in providers.ontology()["skills"] and "car_cabin" not in providers.ontology()["skills"]
        assert providers.main(["--interface", "--provides", car, "car_cabin"]) == 0
        assert "car_cabin" in capsys.readouterr().out
        assert providers.main(["--interface", "--provides", car, "home"]) == 2       # not one of the car's skills
        assert providers.main(["--interface", "--provides", os.path.join(d, "none.yaml")]) == 2
        assert providers.main(["--interface", "--provides"]) == 2


def test_a_ports_own_check_reads_the_table_given():
    """--provides reaches a plugin whose adapter is its port: its port's skills (here home, from the tuya fixture's port)
    are judged against the table given. CONTROL: against hers they are tied; against a car table without home, the port
    check says home is not one of its skills."""
    import shutil
    tuya = os.path.join(os.path.dirname(os.path.abspath(__file__)), "testdata", "adapters", "tuya")
    man = {"name": "tuya", "kind": "endpoints", "module": {"wasm": "x.wasm", "tools": [
        {"name": n} for n in ("tuya_control", "lamp_dim", "tuya_devices", "docs_read")]}}
    with tempfile.TemporaryDirectory() as d:
        yaml.safe_dump(man, open(os.path.join(d, "plugin.yaml"), "w"))
        shutil.copy(os.path.join(tuya, "port.rows"), d)
        car = os.path.join(d, "car.yaml")
        yaml.safe_dump({"skills": {"car_air": {"classes": ["cooling"], "port": "the car's"}}}, open(car, "w"))
        hers = providers.check(d, providers.ontology())[2]
        theirs = [why for what, why in providers.check(d, providers.ontology(table=car))[2] if what == "port"]
    assert hers == []
    assert any(w.startswith("home: not one of her skills") and "car_air" in w for w in theirs), theirs


def test_what_a_port_plugin_reads_is_counted_as_read():
    """read_by of a plugin whose adapter is its port: its reads_as values and observed readings (the kitchen fixture
    reads temperature and presence here). CONTROL: a port that reads nothing (tuya), and a folder with neither file."""
    here = os.path.dirname(os.path.abspath(__file__))
    adapters = os.path.join(here, "testdata", "adapters")
    assert {("temperature", "here"), ("presence", "here")} <= providers.read_by(os.path.join(adapters, "kitchen"))
    assert providers.read_by(os.path.join(adapters, "tuya")) == set()
    with tempfile.TemporaryDirectory() as d:
        assert providers.read_by(d) == set()
