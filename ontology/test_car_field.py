"""The car's field (ontology/fields/car.yaml) is held to the signal set (ontology/fields/vss.tsv) by car_field.py.

Each thing the check claims has a planted fault here, and a control: the file as it is has no problem, and the fault
is found by its own sentence and by no other. Run: python3 -m pytest ontology/test_car_field.py"""
import copy
import os

import car_field

HERE = os.path.dirname(os.path.abspath(__file__))
FIELD = car_field.load()
CATALOGUE = car_field.signals(FIELD)
APPLIES = car_field.applying()


def found(field=FIELD, catalogue=CATALOGUE):
    return car_field.problems(field, catalogue, APPLIES)


def planted(change):
    field = copy.deepcopy(FIELD)
    change(field)
    return found(field)


def test_the_field_as_it_is_has_no_problem():
    assert found() == []


def test_the_extract_says_what_it_was_made_from():
    _, head = car_field.vss_extract.read(os.path.join(HERE, "fields", FIELD["signals"]))
    text = "\n".join(head)
    assert "Mozilla Public License 2.0" in text and "made from: " in text and "sha256: " in text
    assert "VSS version, as the catalogue states it: 6.0" in text
    assert f"leaves: {len(CATALOGUE)}" in text and len(CATALOGUE) > 1000
    assert "release/6.0 at 20c609bf" in text and "agl_vss_overlay.vspec" in text and "No description" in text
    marks = [row["from"] for row in CATALOGUE.values()]
    assert marks.count("agl") == 24 and marks.count("agl-changed") == 2 and marks.count("") == len(CATALOGUE) - 26
    assert CATALOGUE["Vehicle.Cabin.SteeringWheel.Switches.Voice"]["from"] == "agl"
    assert CATALOGUE["Vehicle.Powertrain.Transmission.SelectedGear"] == {"type": "sensor", "datatype": "int8", "unit": "", "min": "", "max": "", "allowed": [], "from": "agl-changed"}
    assert all(row["from"] == "" for path, row in CATALOGUE.items() if path.startswith("Vehicle.Cabin.HVAC."))   # the climate's are COVESA's own


COUNTS = {"Vehicle.Cabin.HVAC": 31, "Vehicle.Cabin.Door": 44, "Vehicle.Body.Trunk": 10, "Vehicle.Body.Hood": 3, "Vehicle.Cabin.Sunroof": 5,
          "Vehicle.Cabin.RearShade": 3, "Vehicle.Cabin.Seat": 342, "Vehicle.Body.Mirrors": 12, "Vehicle.Cabin.RearviewMirror": 1,
          "Vehicle.Cabin.Light": 43}


def test_a_covered_branch_is_covered_signal_by_signal():
    """Each branch whole: every signal under it is some row's or is left out with its reason, and no row is of
    another branch. The counts are the catalogue's (IVX-VEH-002 sections 5.1 to 5.5 name the same)."""
    assert FIELD["branches"] == list(COUNTS)
    rows = {path for e in FIELD["entities"].values() for _, path in car_field.paths(e)}
    assert not rows & set(FIELD["left_out"])
    covered = rows | set(FIELD["left_out"])
    for branch, count in COUNTS.items():
        under = {p for p in CATALOGUE if p.startswith(branch + ".")}
        assert len(under) == count and under <= covered, branch
    assert len(covered) == sum(COUNTS.values()) == 494


def test_a_thing_that_opens_shuts_or_locks_can_be_read_as_it_stands():
    """car_things' family for it, and the table: a yes or no that says which is opened and which closed, or a
    position whose ends the catalogue gives. Planted: a word that is none; a yes or no half said; a position of an
    opening with nothing about its ends; an end outside the bounds; a thing of such a class with no reading at all."""
    assert car_field.standing() == ["opened", "closed", "ajar"]
    entities = FIELD["entities"]
    assert entities["sunroof"]["properties"]["position"]["ends"] == {-100: "ajar", 0: "closed", 100: "opened"}   # tilted is not closed
    assert entities["door_lock"]["properties"]["stands"]["stands"] == {True: "closed", False: "opened"}          # locked stands closed
    for name in ("window", "window_shade", "door", "trunk", "hood", "sunroof_shade", "rear_shade"):
        assert entities[name]["properties"]["position"]["ends"] == "vehicle", name   # which end is open is the vehicle's fact

    def a_word(field):
        field["entities"]["window"]["properties"]["stands"]["stands"] = {True: "open", False: "closed"}
    assert planted(a_word) == ["window.stands: 'open' is not how a thing stands (opened, closed, ajar)"]

    def half(field):
        field["entities"]["door_lock"]["properties"]["stands"]["stands"] = {True: "closed"}
    assert planted(half) == ["door_lock.stands: `stands` says what yes is and what no is, both"]

    def no_ends(field):
        del field["entities"]["window"]["properties"]["position"]["ends"]
    assert planted(no_ends) == ["window.position: a position of a thing that opens and shuts, and nothing says what its ends are (`ends`)"]

    def guessed(field):
        field["entities"]["rear_shade"]["properties"]["position"]["ends"] = "0 is closed"
    assert planted(guessed) == ["rear_shade.position: `ends` is a table from a value to how it stands, or 'vehicle', not '0 is closed'"]

    def outside(field):
        field["entities"]["sunroof"]["properties"]["position"]["ends"] = {-100: "ajar", 0: "closed", 120: "opened"}
    assert planted(outside) == ["sunroof.position: its end 120 is outside its bounds [-100, 100]"]

    def unread(field):
        del field["entities"]["child_lock"]["properties"]["stands"]["stands"]
    assert planted(unread) == ["child_lock: nothing here tells how it stands (a yes or no with `stands`, or a position with its `ends`)"]


def test_a_part_names_its_whole_and_a_seats_place_is_a_place():
    """`part_of` is another entity of the table (car_things: what a thing is part of). A middle seat is a place."""
    wholes = {name: e["part_of"] for name, e in FIELD["entities"].items() if "part_of" in e}
    assert wholes == {"window_shade": "window", "door_lock": "door", "child_lock": "door", "trunk_lock": "trunk", "trunk_light": "trunk",
                      "sunroof_shade": "sunroof", "mirror_heating": "mirror", "seat_warmth": "seat", "seat_massage": "seat"}

    def no_whole(field):
        field["entities"]["seat_massage"]["part_of"] = "chair"
    assert planted(no_whole) == ["seat_massage: part of 'chair', which is no other entity here"]

    def of_itself(field):
        field["entities"]["seat"]["part_of"] = "seat"
    assert planted(of_itself) == ["seat: part of 'seat', which is no other entity here"]

    def no_place(field):
        field["entities"]["seat"]["at"]["side"] = ["DriverSide", "Centre", "PassengerSide"]
    problems = planted(no_place)
    assert problems[0] == "seat: 'Centre' is no place of the car"
    # and what follows from it: the rows it then forms are not in the catalogue, and the middle seats' own are in no row
    assert all("Centre" in p or (".Middle." in p and "in no row and not left out" in p) for p in problems)


def test_bounds_with_one_end_and_what_is_never_set():
    """A bound the catalogue leaves open at one end is said so (a seat's position: from 0, no upper end). The seat's
    own buttons are actuators in the catalogue and are never set by us: 24 for each of 6 seats, and none has a deed."""
    seat = FIELD["entities"]["seat"]["properties"]
    assert seat["position"]["bounds"] == [0, None] and FIELD["entities"]["rearview_mirror"]["properties"]["dimming"]["bounds"] == [None, 100]

    def closed(field):
        field["entities"]["seat"]["properties"]["position"]["bounds"] = [0, 1000]
    problems = planted(closed)
    assert len(problems) == 6 and all("the bounds are 0 to none in the catalogue, [0, 1000] here" in p for p in problems)

    def opened(field):
        field["entities"]["seat"]["properties"]["lumbar"]["bounds"] = [0, None]
    assert len(planted(opened)) == 6
    hand = FIELD["entities"]["seat_hand"]["properties"]
    assert len(hand) == 24 and all(p["set"] == "never" and "deeds" not in p and p["leaf"].endswith("SwitchEngaged") for p in hand.values())
    assert sum(1 for _ in car_field.paths(FIELD["entities"]["seat_hand"])) == 144
    six = [n for n, p in seat.items() if str(p["set"]).startswith("ask: the owner")]
    assert six == ["position", "height", "tilt", "recline", "lumbar", "headrest_height"]

    def pressed(field):
        field["entities"]["seat_restraint"]["properties"]["belted"]["set"] = "yes"
    problems = planted(pressed)
    assert len(problems) == 6 and all("set: yes, and the catalogue calls it a sensor" in p for p in problems)


def test_part_2_1_names_no_deed_on_the_cabins_things():
    """What the nine branches of step 2 have so far is read: a row that waits says for what, and none is set yet."""
    climate = {"station", "air_conditioning", "recirculation", "defroster", "cabin_air"}
    waits = set()
    for name, entity in FIELD["entities"].items():
        if name in climate:
            continue
        for p_name, prop in entity["properties"].items():
            assert "deeds" not in prop and prop["set"] != "yes" and prop["set"] is not True, f"{name}.{p_name}"
            if prop["set"] != "never":
                waits.add(prop["set"].split(" (")[0])
    assert waits == {"ask: part 2.2 of the ontology's step 2", "ask: the owner, question 1 of IVX-VEH-002", "ask: the owner: what must hold before a seat moves"}


def test_planted_a_path_that_is_not_there():
    def wrong(field):
        field["entities"]["station"]["properties"]["temperature"]["leaf"] = "Temperatur"
    problems = planted(wrong)
    assert sum("no such signal in the catalogue" in p for p in problems) == 8      # one for each of the eight stations
    assert any("Vehicle.Cabin.HVAC.Station.Row1.Driver.Temperatur)" in p for p in problems)


def test_planted_a_wrong_unit():
    def wrong(field):
        field["entities"]["station"]["properties"]["temperature"]["unit"] = "Fahrenheit"
    problems = planted(wrong)
    assert len(problems) == 8 and all("unit is 'Celsius' in the catalogue, 'Fahrenheit' here" in p for p in problems)


def test_planted_a_sensor_that_may_be_set():
    def wrong(field):
        field["entities"]["cabin_air"]["properties"]["measured"]["set"] = "yes"
    assert planted(wrong) == ["cabin_air.measured (Vehicle.Cabin.HVAC.AmbientAirTemperature): set: yes, and the catalogue calls it a sensor"]


def test_planted_a_signal_of_a_covered_branch_that_nobody_takes():
    def wrong(field):
        del field["left_out"]["Vehicle.Cabin.HVAC.PowerOptimizeLevel"]
    assert planted(wrong) == ["branches: Vehicle.Cabin.HVAC.PowerOptimizeLevel is under Vehicle.Cabin.HVAC, in no row and not left out"]


def test_planted_a_signal_the_catalogue_gains():
    """The other way round: the catalogue has one more signal in a covered branch than the file knows."""
    more = dict(CATALOGUE)
    more["Vehicle.Cabin.HVAC.IsAutoOn"] = {"type": "actuator", "datatype": "boolean", "unit": "", "min": "", "max": "", "allowed": [], "from": ""}
    assert found(catalogue=more) == ["branches: Vehicle.Cabin.HVAC.IsAutoOn is under Vehicle.Cabin.HVAC, in no row and not left out"]


def test_planted_bounds_and_words_that_are_not_the_catalogues():
    def bounds(field):
        field["entities"]["station"]["properties"]["fan"]["bounds"] = [0, 10]
    def claimed(field):
        field["entities"]["station"]["properties"]["temperature"]["bounds"] = [16, 28]   # the vehicle's, not the catalogue's
    def unsaid(field):
        field["entities"]["station"]["properties"]["fan"]["bounds"] = "vehicle"          # the catalogue has them
    def words(field):
        field["entities"]["station"]["properties"]["air_to"]["words"] = ["UP", "DOWN"]
    assert all("the bounds are 0 to 100 in the catalogue, [0, 10] here" in p for p in planted(bounds)) and len(planted(bounds)) == 8
    assert all("the bounds are none to none in the catalogue, [16, 28] here" in p for p in planted(claimed)) and len(planted(claimed)) == 8
    assert all("the catalogue has bounds (0 to 100), here 'vehicle'" in p for p in planted(unsaid)) and len(planted(unsaid)) == 8
    assert all("the allowed words are ['UP', 'MIDDLE', 'DOWN'] in the catalogue" in p for p in planted(words)) and len(planted(words)) == 8


def test_planted_a_deed_that_does_not_apply_and_a_place_that_is_none():
    def deed(field):
        field["entities"]["recirculation"]["properties"]["going"]["deeds"] = ["begin", "reserve"]
    def place(field):
        field["entities"]["air_conditioning"]["at"] = "roof"
    def side(field):
        del field["places"]["driver_side"]["is"]["MIDDLE"]
    def mode(field):
        field["modes"]["automatic"]["keeps"].append("station.mood")
    assert planted(deed) == ["recirculation.going: the deed 'reserve' does not apply to the class 'recirculating'"]
    assert planted(place) == ["air_conditioning: 'roof' is no place of the car"]
    assert planted(side) == ["places.driver_side: the catalogue's words are ['LEFT', 'MIDDLE', 'RIGHT'], here ['LEFT', 'RIGHT']"]
    assert planted(mode) == ["modes.automatic: keeps 'station.mood', which is no property of an entity here"]


def test_the_drivers_side_is_turned_by_the_catalogues_own_rule():
    assert FIELD["places"]["driver_side"]["is"] == {"LEFT": "left", "MIDDLE": "left", "RIGHT": "right"}


def test_what_cannot_be_judged_as_her_class_is_no_row():
    """The control for the deeds: the classes of the climate's entities are hers and take the deeds their rows name."""
    for deed, cls in (("set", "climate"), ("raise", "climate"), ("begin", "cooling"), ("end", "recirculating"), ("begin", "demisting"), ("begin", "regulating")):
        assert APPLIES(deed, cls), (deed, cls)
    assert not APPLIES("reserve", "climate") and not APPLIES("open", "climate")
