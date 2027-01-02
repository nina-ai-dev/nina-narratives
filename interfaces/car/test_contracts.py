"""The car world's contracts, held to their form.

    METISC=... python3 -m pytest -q interfaces/car/test_contracts.py
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "sitl"))
sys.path.insert(0, str(HERE))
import contracts as world_contracts   # noqa: E402  (the checker of interfaces/world: the same schema)

METISC = os.environ.get("METISC", "")
CONTRACTS = world_contracts.load(HERE)
NAMES = ("car_cabin", "car_company", "car_faults", "car_fit", "car_forecast", "car_moment", "car_reach", "car_signals", "car_standing", "car_state", "car_things", "car_turn")
SOURCE = re.compile(r"Vehicle\.[A-Z]|\bCAN\b|\bVSS\b|(?i:flexray|kuksa|databroker|tipc|grpc)|0x[0-9a-fA-F]{2,}")


def declared(name):
    text = (HERE / f"{name}.llp").read_text()
    return {m.group(1): [a.strip() for a in m.group(2).split(",")] for m in re.finditer(r"^pred (\w+)\(([^)]*)\)", text, re.M)}


def types(name):
    text = (HERE / f"{name}.llp").read_text()
    return {m.group(1): m.group(2).split() for m in re.finditer(r"^type (\w+) \{([^}]*)\}", text, re.M)}


def test_three_contracts_in_the_worlds_schema():
    assert tuple(sorted(CONTRACTS)) == NAMES
    assert world_contracts.check_schema(CONTRACTS) == []
    for c in CONTRACTS.values():
        assert c["owner"] == ("person" if c["family"] == "car_turn" else "world") and c["contract"], c["family"]


def test_read_only_nothing_denotes_a_deed():
    for name, c in CONTRACTS.items():
        assert c["commands"] == {} and c["receipts"] == {"via": "none"} and c["edges"] == [], name
        words = set(re.findall(r"[a-z_]+", re.sub(r"%.*", "", (HERE / f"{name}.llp").read_text())))
        deeds = {"set", "command", "actuate", "write", "request", "target", "open", "close", "start", "stop"}
        if name == "car_faults":
            deeds -= {"stop"}   # a member of fault_drive: the advice to stop safely, said to a person, and no deed
        assert not words & deeds, name


def test_every_reading_is_given_by_a_port_and_has_its_unknown():
    preds = {}
    for name in NAMES:
        for p in declared(name):
            assert p not in preds, f"{p} is declared twice"
            preds[p] = name
    given = {}
    for name, c in CONTRACTS.items():
        for port, spec in c["ports"].items():
            assert spec["world_port"] == port and isinstance(spec["keys"], list), port
            unknown = spec["unknown"]
            if "family" in spec:
                assert unknown in spec["family"], f"{port}: its unknown is a member of its family"
            else:
                assert unknown == "withdrawn", f"{port}: a reading with no family is withdrawn when it is not known"
            for g in ([] if spec["gives"] == "none" else re.findall(r"(\w+)\(", spec["gives"])):
                assert g in preds, f"{port} gives {g}, which no contract declares"
                given.setdefault(g, []).append(f"{name}.{port}")
    assert set(given) == set(preds), f"declared and given by no port: {set(preds) - set(given)}"
    # one authority for a fact: a pred two ports give is given for different things (what each keeps, or a quality each measures)
    assert {p: ports for p, ports in given.items() if len(ports) > 1} == {
        "available": ["car_cabin.kept", "car_signals.air_headroom"], "would_help": ["car_cabin.kept", "car_signals.air_headroom"],
        "level_in": ["car_cabin.sound_level", "car_signals.air_temperature", "car_signals.air_freshness", "car_signals.cabin_light"]}


def test_a_family_in_a_contract_is_the_type_in_its_declarations():
    assert types("car_state") == {"car_state": ["parked", "started", "driving", "state_unknown"]}
    assert CONTRACTS["car_state"]["ports"]["vehicle_mode"]["family"] == types("car_state")["car_state"]
    degree = types("car_signals")["degree"]
    for name, port in (("car_signals", "air_temperature"), ("car_signals", "air_freshness"), ("car_signals", "cabin_light"), ("car_cabin", "sound_level")):
        assert CONTRACTS[name]["ports"][port]["family"] == degree, port
    assert CONTRACTS["car_cabin"]["ports"]["audience"]["family"] == types("car_cabin")["audience"]
    assert CONTRACTS["car_cabin"]["ports"]["turn_seat"]["family"] == types("car_cabin")["placing"]
    assert CONTRACTS["car_company"]["ports"]["company"]["family"] == types("car_company")["company_state"]
    assert set(types("car_signals")["quality"]) == {"temperature", "noise", "light", "freshness"}
    for port, family in (("reach", "reach"), ("outcome", "outcome")):
        assert CONTRACTS["car_reach"]["ports"][port]["family"] == types("car_reach")[family], port
    for port, family in (("standing", "stands"), ("state", "condition")):
        assert CONTRACTS["car_things"]["ports"][port]["family"] == types("car_things")[family], port
        assert CONTRACTS["car_things"]["ports"][port]["unknown"] == types("car_things")[family][-1], port
    assert sum("Tilted is not closed" in c for c in CONTRACTS["car_things"]["contract"]) == 1
    # by class, for her director: the one family of words of car_things, declared there
    assert CONTRACTS["car_standing"]["ports"]["standing_at"]["family"] == types("car_things")["stands"] and types("car_standing") == {}
    # where several things share one word, `order` gives it for every mixture: it has the whole family, and "closed" comes last
    port = CONTRACTS["car_standing"]["ports"]["standing_at"]
    assert sorted(port["order"]) == sorted(port["family"]) and port["order"][-1] == "closed"
    # an edge of a reading names the port it is the edge of, in the same file, with its keys
    for c in CONTRACTS.values():
        for port in c["ports"].values():
            assert "moved" not in port or c["ports"][port["moved"]]["keys"] == port["keys"]
            if "looks" in port:     # looked at again when another reading, of any contract, becomes another
                assert c["ports"][port["looks"]]["keys"] == port["keys"] and "family" in port_of(port["when"])
    for port in ("room", "way_out"):
        assert CONTRACTS["car_fit"]["ports"][port]["family"] == types("car_fit")["fit"], port
    # said once, for every thing: a whole that cannot be moved is refused, never done on a part in its place
    assert sum("never carried out on a part in the whole's place" in c for c in CONTRACTS["car_reach"]["contract"]) == 1
    # the climate plugin's four readings are members of the one family, as it named them
    assert {"free", "at_end", "fixed", "unseen"} < set(types("car_reach")["reach"])


def test_company_is_told_of_matters_that_are_classes_of_hers():
    llp = re.sub(r"%.*", "", "".join((ROOT / "ontology/classes" / f).read_text() for f in ("facts.llp", "car.llp")))
    classes = {w for m in re.finditer(r"^type (?:class|\w+ < class)\s*\{([^}]*)\}", llp, re.M) for w in m.group(1).split()}
    told = CONTRACTS["car_company"]["ports"]["company"]["told_for"]
    assert told and set(told) <= classes, set(told) - classes


def port_of(name):
    contract, port = name.split("/")
    return CONTRACTS[contract]["ports"][port]


def test_what_a_turn_tells_has_words_of_hers_and_an_answer():
    """Every key of a port has its words, each a class, a place or a family's word of hers; the readings it goes with are
    ports of the same key; what is said of it is a conclusion of a rule that has a sentence, with a weight of moment's."""
    turn = CONTRACTS["car_turn"]
    llp = {p: re.sub(r"%.*", "", (ROOT / "ontology" / p).read_text()) for p in ("classes/facts.llp", "classes/car.llp", "behavior/qualities/facts.llp", "policy/moment/facts.llp")}
    members = lambda p, t: {w for m in re.finditer(rf"^type (?:{t}|\w+ < {t})\s*\{{([^}}]*)\}}", llp[p], re.M) for w in m.group(1).split()}
    hers = {"class": members("classes/facts.llp", "class") | members("classes/car.llp", "class"), "sphere": members("behavior/qualities/facts.llp", "sphere"),
            "stands": set(types("car_things")["stands"]) - {"stands_unknown"}}
    for name, port in turn["ports"].items():
        assert list(port["words"]) == port["keys"] and port["means"], name
        for key, words in port["words"].items():
            if isinstance(words, str):
                assert port_of(words)["family"] == types("car_faults")[key], (name, key)
            else:
                assert set(words) <= hers[key] and all(words.values()), (name, key, set(words) - hers[key])
        for other in port.get("with", []):
            assert port_of(other)["keys"] == port["keys"], (name, other)
        assert "of" not in port or port_of(port["of"])["keys"] == port["keys"][:-1], name
    rules = "".join((ROOT / "ontology/policy" / u / f"{u}.llp").read_text() for u in ("accounts", "amiss", "faults", "fit", "forecast", "referent")) + (ROOT / "ontology/behavior/surmise/surmise.llp").read_text()
    weights = re.search(r"^type weight \{([^}]*)\}", llp["policy/moment/facts.llp"], re.M).group(1).split()
    for pred, weight in turn["says"].items():
        assert weight in weights, pred
        said = re.findall(rf"^ *%% (.*)\n *(?:qui )?\w+ \[dyn\] :[^.]*-o[^.]*\b{pred}\(", rules, re.M)
        assert said and any(not s.startswith("(") for s in said), pred


def test_the_fault_units_systems_and_words_are_the_contracts():
    """Her vocabulary has the systems (ontology/classes/car.llp); the contract states the same list for her host and
    for the plugin's table of codes. Its preds are the unit's inputs that her world tells, with the same arguments."""
    facts = re.sub(r"%.*", "", (ROOT / "ontology/policy/faults/facts.llp").read_text())
    tree = re.sub(r"%.*", "", (ROOT / "ontology/classes/car.llp").read_text())
    unit = re.sub(r"%.*", "", (ROOT / "ontology/policy/faults/faults.llp").read_text())
    t = types("car_faults")
    systems, groups = (re.search(rf"type {x} \{{([\w\s]+)\}}", tree).group(1).split() for x in ("car_system < class", "car_group < car_system"))
    assert sorted(systems + groups) == sorted(t["car_system"]) and not set(systems) & set(groups)
    for own in ("fault_weight", "fault_drive"):
        assert re.search(rf"^type {own}(?: < gravity)? \{{([^}}]*)\}}", facts, re.M).group(1).split() == t[own], own
    port = CONTRACTS["car_faults"]["ports"]["fault_report"]
    assert port["family"] == t["car_system"] and port["unknown"] == "vehicle_system"
    for p, args in declared("car_faults").items():
        m = re.search(rf"^pred {p}\(([^)]*)\)", unit, re.M)
        assert m and [a.strip() for a in m.group(1).split(",")] == args, p
    assert re.search(r"^pred fault_start : ", unit, re.M) and re.search(r"^pred fault_start : ", (HERE / "car_faults.llp").read_text(), re.M)
    spans = CONTRACTS["car_faults"]["spans"]
    assert spans == {"stands_s": 2, "absent_s": 60}
    for key in spans:
        assert sum(f"spans.{key}" in c for c in CONTRACTS["car_faults"]["contract"]) >= 1, key


def test_the_company_units_read_the_contract_and_never_take_unknown_for_alone():
    """ontology/policy/confidence declares the reading and its family itself, audience_leave the two that go with it
    (two programs, until the units include the contract): the same names, arguments and members, in the same order."""
    read = lambda p: re.sub(r"%.*", "", (ROOT / "ontology/policy" / p).read_text())
    units = {u: read(f"{u}/{u}.llp") for u in ("confidence", "audience_leave")}
    t = types("car_company")["company_state"]
    assert re.search(r"^type company_state \{([^}]*)\}", read("confidence/facts.llp"), re.M).group(1).split() == t
    makers = CONTRACTS["car_company"]["ports"]["makers"]
    assert makers["family"] == types("car_company")["maker_state"] == re.search(r"^type maker_state \{([^}]*)\}", read("audience_leave/facts.llp"), re.M).group(1).split()
    assert makers["unknown"] == "maker_unknown" and re.search(r"unowned\(maker_unknown\)", read("audience_leave/facts.llp"))
    assert set(makers["told_for"]) <= set(CONTRACTS["car_company"]["ports"]["company"]["told_for"])
    port = CONTRACTS["car_company"]["ports"]["company"]
    assert port["unknown"] == CONTRACTS["car_company"]["freshness"]["feed_down"] == "company_unknown"
    owner = {"company": "confidence", "maker_of": "audience_leave", "maker_asks": "audience_leave"}
    assert declared("car_company").keys() == owner.keys()
    for p, args in declared("car_company").items():
        m = re.search(rf"^pred {p}\(([^)]*)\)", units[owner[p]], re.M)
        assert m and [a.strip() for a in m.group(1).split(",")] == args, p
    # what may be said, shown or answered because of who is there is so on a positive reading: no rule names the
    # unknown, and only the word into one person's ear and the question to the maker go by with_others
    def readers(text, state):
        return sorted(re.findall(r"^\s*(?:qui )?(\w+) \[dyn\] :(?:(?!-o).)*?\$company\(K, %s\)" % state, text, re.M | re.S))
    both = "\n".join(units.values())
    assert readers(both, "company_unknown") == [] and not re.search(r"\$company\(K, [A-Z]", both)
    assert readers(both, "alone") == ["confidence_alone", "confidence_own", "leave_covers"]
    assert readers(both, "with_others") == ["confidence_ear", "leave_ask"]
    # no number of people, no seat and no name: one matter, one state
    assert all(a in ("class", "company_state", "maker_state") for args in declared("car_company").values() for a in args)


def test_the_referent_units_readings_are_the_contracts():
    """ontology/policy/referent reads two readings of the contracts: whose seat a request came from, and how a thing
    is. It says the second over a class, as every unit of hers does: which thing it is rides beside the atom."""
    facts = re.sub(r"%.*", "", (ROOT / "ontology/policy/referent/facts.llp").read_text())
    unit = re.sub(r"%.*", "", (ROOT / "ontology/policy/referent/referent.llp").read_text())
    for name, own in (("car_cabin", "placing"), ("car_things", "condition")):
        assert re.search(rf"^type {own} \{{([^}}]*)\}}", facts, re.M).group(1).split() == types(name)[own], own
    assert re.search(r"^pred asker_seat\(placing\)", unit, re.M) and declared("car_cabin")["asker_seat"] == ["placing"]
    assert re.search(r"^pred condition_of\(class, condition\)", unit, re.M) and declared("car_standing")["condition_of"] == ["class", "condition"]
    # by class it has a word only where every thing of the class has it: whichever was meant, it is true of it
    port = CONTRACTS["car_standing"]["ports"]["condition_of"]
    assert port["family"] == types("car_things")["condition"] and port["several"] == "alike" and "order" not in port
    # everything but its unknown is a reading she can tell
    assert set(re.findall(r"\breported\((\w+)\)", facts)) == set(types("car_things")["condition"]) - {"condition_unknown"}


def test_a_directors_unit_reads_its_contract_word_for_word():
    """The unit that reads a contract declares its preds with the same arguments and its family with the same members."""
    for contract, units, family in (("car_standing", "standing accounts amiss referent", "stands"), ("car_forecast", "forecast", None), ("car_fit", "fit", "fit")):
        text = re.sub(r"%.*", "", "".join(p.read_text() for unit in units.split() for p in sorted((ROOT / "ontology" / "policy" / unit).glob("*.llp"))))
        assert declared(contract), contract
        for p, args in declared(contract).items():
            m = re.search(rf"^pred {p}\(([^)]*)\)", text, re.M)
            assert m and [a.strip() for a in m.group(1).split(",")] == args, (units, p)
        if family:
            own = re.search(rf"^type {family} \{{([^}}]*)\}}", text, re.M).group(1).split()
            assert own == types("car_things" if contract == "car_standing" else contract)[family], units


def test_the_driving_units_car_state_is_the_contracts():
    """Her director's driving unit declares the family itself (two programs, until the unit includes the contract)."""
    driving = (ROOT / "ontology" / "policy" / "driving" / "facts.llp").read_text() + (ROOT / "ontology" / "policy" / "driving" / "driving.llp").read_text()
    m = re.search(r"^type car_state \{([^}]*)\}", driving, re.M)
    assert m and m.group(1).split() == types("car_state")["car_state"]
    assert re.search(r"^pred car\(car_state\)", driving, re.M) and declared("car_state") == {"car": ["car_state"]}
    assert "invariant one_car_state (car) : 1." in driving and "invariant one_car_state (car) : 1." in (HERE / "car_state.llp").read_text()


def test_the_accounts_units_standing_is_the_contracts():
    """ontology/policy/accounts compares what is said of a thing with how the car reads it: in the contract's words."""
    facts = (ROOT / "ontology" / "policy" / "accounts" / "facts.llp").read_text()
    m = re.search(r"^type stands \{([^}]*)\}", (ROOT / "ontology/policy/standing/standing.llp").read_text(), re.M)
    assert m and m.group(1).split() == types("car_things")["stands"] == CONTRACTS["car_things"]["ports"]["standing"]["family"]
    assert re.findall(r"^unread\((\w+)\)", facts, re.M) == [CONTRACTS["car_things"]["ports"]["standing"]["unknown"]]


def test_no_name_is_a_signal_path_a_frame_or_a_transport():
    for name in NAMES:
        for suffix in (".llp", ".yaml"):
            text = (HERE / (name + suffix)).read_text()
            code = "\n".join(re.sub(r"(#|%).*", "", line) for line in text.splitlines())
            code = re.sub(r'^\s*- ".*"$', "", code, flags=re.M)   # the contract's clauses are sentences, and may say what is never named
            assert not SOURCE.search(code), f"{name}{suffix}: {SOURCE.search(code).group(0)}"
    assert SOURCE.search("Vehicle.Cabin.Seat") and SOURCE.search("over gRPC")   # CONTROL
    for name in ("car_signals",):
        assert not re.search(r"\b(speed|gear)\b", (HERE / f"{name}.llp").read_text()), "the car's state has its own authority"


@pytest.mark.skipif(not METISC, reason="needs METISC")
def test_the_declarations_compile_together_in_one_program_and_each_reading_can_be_read():
    names = sorted({t for n in NAMES for m in re.finditer(r"^types \(([^)]*)\)\.", (HERE / f"{n}.llp").read_text(), re.M) for t in m.group(1).split()} - {t for n in NAMES for t in types(n)})
    preds = {p: args for n in NAMES for p, args in declared(n).items()}
    with tempfile.TemporaryDirectory() as tmp:
        for n in NAMES:
            Path(tmp, f"{n}.llp").write_text((HERE / f"{n}.llp").read_text())
        body = ["catalog car_probe 1.", "layers (dyn).", "stages (act)."]
        body += [f'include "{n}.llp".' for n in NAMES]
        body += [f"type {t} {{{t}_1}}." for t in names]
        body += ["namespace car_probe produce (dyn).", "pred look : car_probe."]
        body += [f"pred saw_{p} : car_probe." for p in preds]
        body += ["stage act {"]
        for p, args in preds.items():
            vs = ", ".join(f"V{i}" for i in range(len(args)))
            body += [f"  %% it reads {p}.", f"  read_{p} [dyn] : look * ${p}({vs}) -o saw_{p}."]
        body += ["}"]
        Path(tmp, "probe.llp").write_text("\n".join(body) + "\n")
        r = subprocess.run([METISC, "probe.llp"], cwd=tmp, capture_output=True, text=True)
        assert (r.stdout + r.stderr).strip().startswith("ok "), r.stdout + r.stderr


def test_the_cars_skills_and_carriers_are_her_ontologys_and_each_carrier_is_a_port():
    """interfaces/car/skills/provides.yaml, read in place of her skills table (providers.py --provides)."""
    import inspect

    import yaml
    sys.path.insert(0, str(ROOT / "ontology"))
    import providers
    if "table" not in inspect.signature(providers.ontology).parameters:
        pytest.skip("providers.py has no --provides yet")
    car = str(HERE / "skills" / "provides.yaml")   # a folder of its own: every .yaml beside the contracts is one
    o = providers.ontology(table=car)
    assert providers.table_flaws(o) == []
    assert sorted(o["skills"]) == ["air", "cabin", "cabin_things", "climate"] and not set(o["skills"]) & set(providers.ontology()["skills"])
    table = yaml.safe_load(open(car))
    for name, skill in table["skills"].items():
        # what goes out in a car is a plugin's verb on a class of the skill, said in its port; her host carries none itself
        assert not skill.get("deeds"), f"{name}: a skill in a car names no deed of its own"
    climate = set(table["skills"]["climate"]["classes"])
    assert climate == {"climate", "cooling", "recirculating", "demisting", "regulating"} and climate <= set(o["hers"])
    for deed, cls in (("set", "climate"), ("raise", "climate"), ("begin", "cooling"), ("end", "recirculating"), ("begin", "demisting"), ("end", "regulating")):
        assert providers.applies(o, deed, cls), f"{deed} on {cls} does not go out"
    assert not providers.applies(o, "open", "climate")     # CONTROL: a deed her tables do not apply there
    things = set(table["skills"]["cabin_things"]["classes"])
    assert things <= set(o["hers"]) and things & climate == {"demisting"}   # a mirror's heating and a pane's defroster: one class, two keepers
    for deed, cls in (("open", "window"), ("shut", "window"), ("shut", "door"), ("open", "lock"), ("begin", "shading"), ("end", "shading"),
                      ("set", "adjusting"), ("set", "seat_adjusting"), ("raise", "seat_tempering"), ("begin", "massaging"), ("set", "lighting")):
        assert providers.applies(o, deed, cls), f"{deed} on {cls} does not go out"
    assert not providers.applies(o, "open", "shading") and not providers.applies(o, "shut", "shading")   # a shade begins and ends
    assert not providers.applies(o, "open", "adjusting")
    ports = {f"{c}.{p}": spec for c, contract in CONTRACTS.items() for p, spec in contract["ports"].items()}
    seen = set()
    for row in table["carriers"]:
        assert row["quality"] in o["qualities"] and row["sphere"] in o["spheres"], row
        assert (row["quality"], row["sphere"]) not in seen, f"two ways in for {row['quality']} {row['sphere']}"
        seen.add((row["quality"], row["sphere"]))
        port = ports[row["map"]]                       # a way in is a port of the car's world
        family = port["family"]
        reads = row["reads"]
        assert reads["unknown"] == port["unknown"], row["map"]
        assert {reads[k] for k in reads if k != "pred"} <= set(family), f"{row['map']}: {reads} is not its family {family}"
        assert reads["pred"] in {p for n in NAMES for p in declared(n)}, reads["pred"]
    assert {q for q, _ in seen} == set(types("car_signals")["quality"]) | {"presence"}, "a quality of the car's world with no way in, or a way in for none"
    assert providers.main(["--interface", "--provides", car]) == 0
    # CONTROLS: a deed the ontology does not apply, a class that is not hers, a carrier of no skill
    for spoil in (lambda t: t["skills"]["air"].update(deeds=[["pause", "cooling"]]),
                  lambda t: t["skills"]["air"].update(classes=["teleporting"]),
                  lambda t: t["carriers"].append({"skill": "home", "quality": "humidity", "sphere": "here"})):
        bad = yaml.safe_load(open(car))
        spoil(bad)
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "p.yaml").write_text(yaml.safe_dump(bad))
            assert providers.table_flaws(providers.ontology(table=str(Path(tmp, "p.yaml")))) != []


def test_a_car_plugins_rules_are_held_to_the_one_vocabulary_of_reach():
    """reach_rules.py on the climate's rules as they stand on the contract (testdata/reach/climate.llp), and on that
    file spoiled: each fault a plugin's rules can have against the family is found by its own sentence."""
    import reach_rules
    text = (HERE / "testdata" / "reach" / "climate.llp").read_text()
    assert reach_rules.problems(text) == []                                                   # CONTROL
    assert reach_rules.family() == types("car_reach")["reach"]
    verbs = sorted(set(re.findall(r"cmd\((\w+)\) \*", text)))
    assert verbs == ["cooler", "fan", "set", "warmer"]
    spoiled = {
        "done on fixed": (text.replace("cmd(set) * $reach(fixed) -o refused(set)", "cmd(set) * $reach(fixed) -o done(set)"),
                          ["set_fixed: done on reach(fixed): something is done only on free"]),
        "no rule for unseen": (re.sub(r"  %%[^\n]*\n  fan_unseen [^\n]*\n", "", text),
                               ["fan: no rule for reach(unseen): asked then, it is answered with nothing"]),
        "no rule for barred": (re.sub(r"  %%[^\n]*\n  warmer_barred [^\n]*\n", "", text),
                               ["warmer: no rule for reach(barred): asked then, it is answered with nothing"]),
        "a word of its own": (text.replace("pred done(verb) : hvac.", "pred done(verb) : hvac.\npred unseen : hvac."),
                              ["pred unseen: a word of its own for a reading the contract declares"]),
        "reach consumed": (text.replace("cmd(cooler) * $reach(free)", "cmd(cooler) * reach(free)"),
                           ["cooler: it consumes reach: the reading is the host's, read with $"]),
        "no member": (text.replace("$reach(at_end) -o refused(warmer)", "$reach(stuck) -o refused(warmer)"),
                      ["warmer_end: reach(stuck) is no member of the family ['free', 'at_end', 'fixed', 'barred', 'absent', 'unseen']"]),
        "no sentence": (text.replace("  %% The zone's fan is set.\n", ""), ["fan: no sentence above it"]),
        "not included": (text.replace('include "interfaces/car/car_reach.llp".', ""),
                         ["it does not include interfaces/car/car_reach.llp: its readings are not the car's one vocabulary"]),
        "cmd only read": (text.replace("fan [dyn] : cmd(fan) * $reach(free)", "fan [dyn] : $cmd(fan) * $reach(free)"),
                          ["fan: it reads cmd and does not take it: the asking stays and is answered again",
                           "fan: no rule for reach(free): asked then, it is answered with nothing"]),
    }
    for what, (bad, want) in spoiled.items():
        assert bad != text, what
        assert reach_rules.problems(bad) == want, what
    # at_end is a verb's own: the climate has it for warmer and cooler and not for a number that is set
    ends = sorted(re.findall(r"cmd\((\w+)\) \* \$reach\(at_end\)", text))
    assert ends == ["cooler", "warmer"]
    # every sentence the climate said before it stood on the contract is said still, word for word (the eight new
    # ones are those of barred and absent)
    said = re.findall(r"^  %% (.*)$", text, re.M)
    assert len(said) == 22 and len([s for s in said if "as the car is now" in s]) == 4 and len([s for s in said if s.startswith("This car has no ")]) == 4


def test_the_examples_of_an_opening_and_a_shade_stand_on_the_contract():
    """testdata/reach/opening.llp, shade.llp, door.llp and lock.llp: what the rules of a plugin that keeps windows,
    shades, doors and locks look like on the one vocabulary. Each verb answers all six readings, at_end too (open
    already, drawn already, locked already). The plugin's verbs are its own: lock and unlock; to her they are a
    lock shut and opened."""
    import reach_rules
    for name, verbs in (("opening", ["open", "shut"]), ("shade", ["clear", "draw"]), ("door", ["open", "shut"]), ("lock", ["lock", "unlock"])):
        text = (HERE / "testdata" / "reach" / f"{name}.llp").read_text()
        assert reach_rules.problems(text) == [], name
        assert sorted(set(re.findall(r"cmd\((\w+)\) \*", text))) == verbs
        for verb in verbs:
            assert sorted(re.findall(r"cmd\(%s\) \* \$reach\((\w+)\)" % verb, text)) == sorted(reach_rules.family()), (name, verb)
        assert len(set(re.findall(r"^  %% (.*)$", text, re.M))) == 11     # twelve rules; one sentence serves both verbs: the car does not say
    shade = (HERE / "testdata" / "reach" / "shade.llp").read_text()
    assert not re.search(r"\b(open|shut|window)\b", shade)             # a shade is drawn and cleared


@pytest.mark.skipif(not METISC, reason="needs METISC")
@pytest.mark.parametrize("name", ["climate", "opening", "shade", "door", "lock"])
def test_the_example_rules_compile_on_the_contract(name):
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, f"{name}.llp").write_text((HERE / "testdata" / "reach" / f"{name}.llp").read_text())
        r = subprocess.run([METISC, f"{name}.llp"], cwd=tmp, capture_output=True, text=True, env=dict(os.environ, METIS_HOME=str(ROOT)))
        assert (r.stdout + r.stderr).strip().startswith("ok "), r.stdout + r.stderr
