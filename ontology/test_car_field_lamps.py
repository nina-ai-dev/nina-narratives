"""The lamps outside and the windshield in the car's field (ontology/fields/car.yaml): readings, and no deed.

Whether a lamp or a wiper is switched from here is the owner's to say (question 2 of IVX-VEH-002): until he has, every
row that could be set waits for him. How a thing is (a lamp defect, a wiper worn or blocked, the washer fluid low) is
a yes or no of the catalogue, said with the words of interfaces/car/car_things.
Run: python3 -m pytest ontology/test_car_field_lamps.py"""
import copy

import car_field

FIELD = car_field.load()
CATALOGUE = car_field.signals(FIELD)
APPLIES = car_field.applying()
BRANCHES = ("Vehicle.Body.Lights", "Vehicle.Body.Windshield")
LAMPS = ["outside_lamps", "low_beam", "high_beam", "fog_lamp", "running_lamp", "parking_lamp", "license_plate_lamp",
         "direction_indicator", "hazard_lamps", "brake_lamp", "backup_lamp"]
PANE = ["wiper", "wiper_drive", "washer_fluid", "windshield_heating"]
QUESTION_2 = "ask: the owner, question 2 of IVX-VEH-002"


def planted(change):
    field = copy.deepcopy(FIELD)
    change(field)
    return car_field.problems(field, CATALOGUE, APPLIES)


def rows(names):
    for name in names:
        for p_name, prop in FIELD["entities"][name]["properties"].items():
            yield name, p_name, prop


def test_the_field_with_the_lamps_and_the_windshield_has_no_problem():
    assert car_field.problems(FIELD, CATALOGUE, APPLIES) == []                                          # CONTROL


def test_both_branches_are_covered_signal_by_signal():
    """62 signals, each in a row of these entities; none is left out, and no other entity reaches into them."""
    assert set(BRANCHES) <= set(FIELD["branches"])
    under = {p for p in CATALOGUE if p.startswith(tuple(b + "." for b in BRANCHES))}
    taken = {path for name in LAMPS + PANE for _, path in car_field.paths(FIELD["entities"][name])}
    assert len(under) == 62 and taken == under
    assert not [p for p in FIELD.get("left_out") or {} if p in under]
    others = {path for name, e in FIELD["entities"].items() if name not in LAMPS + PANE for _, path in car_field.paths(e)}
    assert not others & under
    counts = {name: sum(1 for _ in car_field.paths(FIELD["entities"][name])) for name in LAMPS + PANE}
    assert counts == {"outside_lamps": 2, "low_beam": 2, "high_beam": 2, "fog_lamp": 4, "running_lamp": 2, "parking_lamp": 2,
                      "license_plate_lamp": 2, "direction_indicator": 4, "hazard_lamps": 2, "brake_lamp": 2, "backup_lamp": 2,
                      "wiper": 8, "wiper_drive": 22, "washer_fluid": 4, "windshield_heating": 2}


def test_what_each_is_to_her_and_where():
    e = FIELD["entities"]
    assert all(e[name]["class"] == "exterior_lighting" for name in LAMPS)
    assert all(e[name]["part_of"] == "outside_lamps" for name in LAMPS[1:]) and "part_of" not in e["outside_lamps"]
    assert e["wiper"]["class"] == e["wiper_drive"]["class"] == "wiping" and e["wiper_drive"]["part_of"] == "wiper"
    assert e["washer_fluid"]["class"] == "supply" and e["windshield_heating"]["class"] == "demisting"
    assert {"exterior_lighting", "wiping", "supply", "demisting"} <= set(FIELD["classes"])
    assert e["direction_indicator"]["at"] == {"side": ["Left", "Right"]} and FIELD["places"]["spelled"]["Left"] == "left"
    assert e["low_beam"]["at"] == e["high_beam"]["at"] == "front" and e["brake_lamp"]["at"] == e["backup_lamp"]["at"] == "rear"
    # the catalogue names no end for these, and none is made up
    assert e["running_lamp"]["at"] == e["parking_lamp"]["at"] == e["hazard_lamps"]["at"] == "outside"


def test_nothing_is_set_and_what_could_be_waits_for_the_owner():
    """No row has a deed. An actuator waits for question 2, but for four that are never ours whatever he answers (the
    brake lamp and the backup lamp, which the car lights itself; the arm's measured position, which the catalogue
    calls an actuator) and the heated pane, which waits for another question."""
    waits, never, other = set(), set(), {}
    for name, p_name, prop in rows(LAMPS + PANE):
        assert "deeds" not in prop and prop["set"] not in (True, "yes"), (name, p_name)
        if prop["type"] == "sensor":
            assert prop["set"] == "never", (name, p_name)
        elif str(prop["set"]).startswith(QUESTION_2):
            waits.add((name, p_name))
        elif prop["set"] == "never":
            never.add((name, p_name))
        else:
            other[(name, p_name)] = prop["set"]
    assert never == {("brake_lamp", "going"), ("backup_lamp", "going"), ("wiper_drive", "position")}
    assert list(other) == [("windshield_heating", "going")] and other[("windshield_heating", "going")].startswith("ask: ivx-controller")
    assert waits == {("outside_lamps", "switch"), ("outside_lamps", "high_beam_switch"), ("low_beam", "going"), ("high_beam", "going"),
                     ("fog_lamp", "going"), ("running_lamp", "going"), ("parking_lamp", "going"), ("license_plate_lamp", "going"),
                     ("direction_indicator", "signaling"), ("hazard_lamps", "signaling"),
                     ("wiper", "mode"), ("wiper", "intensity"), ("wiper_drive", "mode"), ("wiper_drive", "target"), ("wiper_drive", "frequency")}


def test_how_each_is_is_the_catalogues_own_yes_or_no():
    """A lamp defect, a wiper worn, its drive blocked or in error, the washer fluid low. A number is a reading: the
    washer's level and the blades' wear have no condition."""
    said = {(name, p_name): (prop["leaf"], prop["condition"]) for name, p_name, prop in rows(LAMPS + PANE) if "condition" in prop}
    sound = lambda word: {True: word, False: "sound"}                                                   # noqa: E731
    lamps = {(name, "defect"): ("IsDefect", sound("defect")) for name in LAMPS[1:]}
    assert said == {**lamps, ("wiper", "worn"): ("IsWipersWorn", sound("worn")),
                    ("wiper_drive", "blocked"): ("IsBlocked", sound("blocked")),
                    ("wiper_drive", "error"): ("IsWiperError", sound("defect")),
                    ("washer_fluid", "low"): ("IsLevelLow", sound("low"))}
    e = FIELD["entities"]
    for name, p_name in (("washer_fluid", "level"), ("wiper", "wear")):
        row = e[name]["properties"][p_name]
        assert "condition" not in row and row["unit"] == "percent" and row["bounds"] == [None, 100]
    assert "condition" not in e["wiper_drive"]["properties"]["overheated"]      # none of the contract's words says overheated


def test_planted_a_deed_on_a_lamp():
    def switched(field):
        field["entities"]["low_beam"]["properties"]["going"]["deeds"] = ["begin", "end"]
    assert planted(switched) == ["low_beam.going: it names deeds and is not set"]

    def set_too(field):       # and set outright: her tables have begin for an exterior lighting, so only the test above holds it
        field["entities"]["low_beam"]["properties"]["going"].update(set="yes", deeds=["begin", "end"])
    assert planted(set_too) == []

    def on_the_defect(field):
        field["entities"]["low_beam"]["properties"]["defect"].update(set="yes", deeds=["begin"])
    assert planted(on_the_defect) == ["low_beam.defect: how a thing is is read, never set",
                                      "low_beam.defect (Vehicle.Body.Lights.Beam.Low.IsDefect): set: yes, and the catalogue calls it a sensor"]


def test_planted_a_wrong_word_for_how_it_is():
    def broken(field):
        field["entities"]["brake_lamp"]["properties"]["defect"]["condition"] = {True: "broken", False: "sound"}
    assert planted(broken) == ["brake_lamp.defect: 'broken' is not how a thing is (sound, worn, low, defect, blocked)"]

    def a_level(field):       # a level worked out from the washer's percentage: refused, it is a reading
        field["entities"]["washer_fluid"]["properties"]["level"]["condition"] = {True: "low", False: "sound"}
    assert planted(a_level) == ["washer_fluid.level: `condition` is of a yes or no; a number is a reading, and no level is worked out from it here"]


def test_planted_a_path_that_is_not_there_and_a_signal_dropped():
    def no_such(field):
        field["entities"]["hazard_lamps"]["properties"]["signaling"]["leaf"] = "IsOn"
    assert planted(no_such) == ["hazard_lamps.signaling (Vehicle.Body.Lights.Hazard.IsOn): no such signal in the catalogue",
                                "branches: Vehicle.Body.Lights.Hazard.IsSignaling is under Vehicle.Body.Lights, in no row and not left out"]

    def dropped(field):
        del field["entities"]["wiper_drive"]["properties"]["overheated"]
    assert planted(dropped) == [f"branches: Vehicle.Body.Windshield.{end}.Wiping.System.IsOverheated is under Vehicle.Body.Windshield, in no row and not left out"
                                for end in ("Front", "Rear")]

    def a_place(field):
        field["entities"]["direction_indicator"]["at"] = {"side": ["Left", "Centre"]}
    problems = planted(a_place)
    assert problems[0] == "direction_indicator: 'Centre' is no place of the car" and len(problems) > 1

    def a_word(field):
        field["entities"]["wiper"]["properties"]["mode"]["words"] = ["OFF", "SLOW", "FAST"]
    assert all("the allowed words are ['OFF', 'SLOW', 'MEDIUM', 'FAST', 'INTERVAL', 'RAIN_SENSOR'] in the catalogue" in p for p in planted(a_word))
    assert len(planted(a_word)) == 2
