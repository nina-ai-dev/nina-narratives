"""The readings of "This car" in the car's field (ontology/fields/car.yaml): tyres, brakes, axles, fuel, charge,
charging, range and service, held to the signal set by car_field.py. Readings only: no row of these has a deed.

Each claim has a control (the file as it is has no problem) and a planted fault found by its own sentence.
Run: python3 -m pytest ontology/test_car_field_thiscar.py"""
import copy

import car_field

FIELD = car_field.load()
CATALOGUE = car_field.signals(FIELD)
APPLIES = car_field.applying()
THESE = ("tyre", "wheel_brake", "axle", "fuel", "charge", "charging", "range", "service")
FLAPS = ("fuel_flap", "charge_port")          # the two that open: things of their own, closures
COUNTS = {"Vehicle.Chassis.Axle": 64, "Vehicle.Powertrain.FuelSystem": 21, "Vehicle.Powertrain.TractionBattery": 96,
          "Vehicle.Powertrain.Range": 1, "Vehicle.Service": 3}


def found(field=FIELD, catalogue=CATALOGUE):
    return car_field.problems(field, catalogue, APPLIES)


def planted(change):
    field = copy.deepcopy(FIELD)
    change(field)
    return found(field)


def under(branch):
    return {p for p in CATALOGUE if p == branch or p.startswith(branch + ".")}


def test_the_field_with_this_cars_readings_has_no_problem():
    assert found() == []                                                                                # CONTROL


def test_each_branch_of_this_car_is_covered_signal_by_signal():
    """Every signal under a claimed branch is a row's, or is left out by its own path or by a key `X.*` above it,
    and none is both. The counts are the catalogue's. Vehicle.Powertrain.Range is one signal claimed alone: the
    range extender's signals beside it are not under it."""
    assert [b for b in FIELD["branches"] if b in COUNTS] == list(COUNTS)
    rows = {path for name in THESE + FLAPS for _, path in car_field.paths(FIELD["entities"][name])}
    left = FIELD["left_out"]
    whole = [k[:-1] for k in left if k.endswith(".*")]
    assert len(rows) == 100
    for branch, count in COUNTS.items():
        signals = under(branch)
        assert len(signals) == count, branch
        for path in signals:
            out = path in left or any(path.startswith(w) for w in whole)
            assert (path in rows) != out, path                           # exactly one of the two
    assert under("Vehicle.Powertrain.Range") == {"Vehicle.Powertrain.Range"}
    per = {name: sum(1 for _ in car_field.paths(FIELD["entities"][name])) for name in THESE + FLAPS}
    assert per == {"tyre": 20, "wheel_brake": 16, "axle": 18, "fuel": 19, "charge": 8, "charging": 13, "range": 1, "service": 3,
                   "fuel_flap": 1, "charge_port": 1}
    assert all(str(why).strip() for why in left.values())


def test_this_car_is_read_and_only_the_two_flaps_open():
    """Readings: no row of these has a deed and none is set, charging's five actuators included: they are shown
    on the Cabin plugin's face and stay `never` until the owner says they may be set (2026-12-25). The fuel flap
    and the charge port's door are things of their own, closures, opened from here and shut by a hand; that they
    open is ivx-controller's reading of the owner's sentence, and the word they stand on says so."""
    shown = []
    for name in THESE:
        for p_name, prop in FIELD["entities"][name]["properties"].items():
            assert "deeds" not in prop and prop["set"] == "never", (name, p_name)
            if prop["type"] == "actuator":
                shown.append((name, p_name))
    assert shown == [("charging", p) for p in ("limit", "start_stop", "timer", "timer_time", "cable_lock")]
    for name in FLAPS:
        flap = FIELD["entities"][name]
        assert flap["class"] == "closure" and flap["ruled"] == "flaps" and list(flap["properties"]) == ["stands"]
        assert flap["properties"]["stands"]["deeds"] == ["open"] and str(flap["properties"]["stands"]["set"]) in ("True", "yes")
    word = FIELD["ruled"]["flaps"]
    assert "can show in cabin pluggin" in word and "IVX-CONTROLLER'S READING" in word and "not his words" in word
    assert "'charging settings in Cabin - only shown' is his word" in word          # the five: his word, no reading
    row = [r for r in car_field.load(car_field.CONDITIONS)["rows"] if r["class"] == "closure"]
    assert [(r["deed"], r["car"], r["gives"]) for r in row] == [("open", ["started", "driving", "state_unknown"], "refused")]
    assert row[0]["ruled"].startswith("ivx-controller's reading") and "If he corrects it, this row goes." in row[0]["ruled"]
    assert FIELD["entities"]["tyre"]["class"] == "tyre" and FIELD["entities"]["fuel"]["class"] == FIELD["entities"]["charge"]["class"] == "supply"
    assert all("class" not in FIELD["entities"][n] for n in ("wheel_brake", "axle", "charging", "range", "service"))
    assert {"tyre", "supply", "closure"} <= set(FIELD["classes"])

    def no_word(field):
        del field["entities"]["fuel_flap"]["ruled"]
    assert planted(no_word) == ["fuel_flap: a closure that is set (stands) and stands on no word of the owner (`ruled`)"]

    def set_it(field):
        field["entities"]["charging"]["properties"]["limit"].update(set="yes", deeds=["set"])
    assert planted(set_it) == ["charging.limit: the deed 'set' does not apply to the class 'None'"]

    def a_sensor(field):
        field["entities"]["fuel"]["properties"]["level"]["set"] = "yes"
    assert planted(a_sensor) == ["fuel.level: set: yes, and no deed of hers moves it",
                                 "fuel.level (Vehicle.Powertrain.FuelSystem.RelativeLevel): set: yes, and the catalogue calls it a sensor"]


def test_how_a_thing_of_this_car_is_comes_from_the_catalogues_own_yes_or_no():
    """`condition` on four rows and no other: a tyre low, a brake worn, a brake's fluid low, the fuel low. No number
    carries one: a pressure, a range and a share of charge are told as they are, and no level is worked out. "Empty"
    and "due" are none of the contract's words (sound, worn, low, defect, blocked): plain yes or no."""
    said = {(name, p_name): prop["condition"] for name in THESE
            for p_name, prop in FIELD["entities"][name]["properties"].items() if "condition" in prop}
    assert said == {("tyre", "low"): {True: "low", False: "sound"}, ("wheel_brake", "worn"): {True: "worn", False: "sound"},
                    ("wheel_brake", "fluid_low"): {True: "low", False: "sound"}, ("fuel", "low"): {True: "low", False: "sound"}}
    for name in THESE:
        for p_name, prop in FIELD["entities"][name]["properties"].items():
            if prop["datatype"] != "boolean":
                assert "condition" not in prop, (name, p_name)
    assert "condition" not in FIELD["entities"]["fuel"]["properties"]["empty"]
    assert "condition" not in FIELD["entities"]["service"]["properties"]["due"]

    def a_level_from_a_number(field):
        field["entities"]["charge"]["properties"]["level"]["condition"] = {True: "low", False: "sound"}
    assert planted(a_level_from_a_number) == ["charge.level: `condition` is of a yes or no; a number is a reading, and no level is worked out from it here"]

    def due(field):
        field["entities"]["service"]["properties"]["due"]["condition"] = {True: "due", False: "sound"}
    assert planted(due) == ["service.due: 'due' is not how a thing is (sound, worn, low, defect, blocked)"]


def test_a_tyre_is_where_the_catalogue_puts_it_and_its_rows_are_the_catalogues():
    tyre = FIELD["entities"]["tyre"]
    assert sorted(path for _, path in car_field.paths(tyre) if path.endswith(".Pressure")) == [
        f"Vehicle.Chassis.Axle.{row}.Wheel.{side}.Tire.Pressure" for row in ("Row1", "Row2") for side in ("Left", "Right")]
    assert FIELD["places"]["spelled"]["Left"] == "left" and FIELD["places"]["spelled"]["Right"] == "right"

    def wrong_unit(field):
        field["entities"]["tyre"]["properties"]["pressure"]["unit"] = "bar"
    problems = planted(wrong_unit)
    assert len(problems) == 4 and all(p.endswith("unit is 'kPa' in the catalogue, 'bar' here") for p in problems)

    def no_spelling(field):
        del field["places"]["spelled"]["Left"]
    assert {f"{name}: 'Left' is no place of the car" for name in ("tyre", "wheel_brake")} <= set(planted(no_spelling))   # the lamps use it too

    def wrong_bounds(field):
        field["entities"]["wheel_brake"]["properties"]["pad_wear"]["bounds"] = [0, 100]
    problems = planted(wrong_bounds)
    assert len(problems) == 4 and all(p.endswith("the bounds are none to 100 in the catalogue, [0, 100] here") for p in problems)


def test_left_out_by_a_key_for_all_under_it_and_a_branch_of_one_signal():
    """The two things the check learnt for these branches. A key `X.*` leaves out every signal under X with one
    reason; planted: one that has nothing under it; one that a row reaches into; one with no reason; one taken
    away. A branch may be one signal claimed alone; planted: the row gone; the branch gone."""
    cells = "Vehicle.Powertrain.TractionBattery.CellVoltage.*"
    assert cells in FIELD["left_out"] and len(under(cells[:-2])) == 5

    def nothing(field):
        field["left_out"]["Vehicle.Powertrain.TractionBattery.Cells.*"] = "as if there were such a branch"
    assert planted(nothing) == ["left_out: Vehicle.Powertrain.TractionBattery.Cells.*: nothing under it in the catalogue"]

    def both(field):
        field["left_out"]["Vehicle.Powertrain.TractionBattery.StateOfCharge.*"] = "as if no row read it"
    assert planted(both) == [f"left_out: Vehicle.Powertrain.TractionBattery.StateOfCharge.*: a row takes Vehicle.Powertrain.TractionBattery.StateOfCharge.{leaf} as well"
                             for leaf in ("Current", "CurrentEnergy", "Displayed")]

    def no_reason(field):
        field["left_out"][cells] = " "
    assert planted(no_reason) == [f"left_out: {cells}: no reason"]

    def taken_away(field):
        del field["left_out"]["Vehicle.Powertrain.TractionBattery.DCDC.*"]
    assert planted(taken_away) == [f"branches: Vehicle.Powertrain.TractionBattery.DCDC.{leaf} is under Vehicle.Powertrain.TractionBattery, in no row and not left out"
                                   for leaf in ("PowerLoss", "Temperature")]

    def row_gone(field):
        del field["entities"]["range"]
    assert planted(row_gone) == ["branches: Vehicle.Powertrain.Range is under Vehicle.Powertrain.Range, in no row and not left out"]

    def branch_gone(field):
        field["branches"].remove("Vehicle.Powertrain.Range")
    assert planted(branch_gone) == ["Vehicle.Powertrain.Range: its branch is not among `branches`"]

    def a_single_path_still(field):
        del field["left_out"]["Vehicle.Powertrain.FuelSystem.IsEngineStopStartEnabled"]
    assert planted(a_single_path_still) == ["branches: Vehicle.Powertrain.FuelSystem.IsEngineStopStartEnabled is under Vehicle.Powertrain.FuelSystem, in no row and not left out"]
