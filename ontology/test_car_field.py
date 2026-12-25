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


def test_a_covered_branch_is_covered_signal_by_signal():
    """The climate's branch whole: every signal under it is some row's or is left out with its reason."""
    under = {p for p in CATALOGUE if p.startswith("Vehicle.Cabin.HVAC.")}
    rows = {path for e in FIELD["entities"].values() for _, path in car_field.paths(e)}
    assert len(under) == 31 and rows | set(FIELD["left_out"]) == under and not rows & set(FIELD["left_out"])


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
