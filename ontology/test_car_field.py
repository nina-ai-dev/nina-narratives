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


# The lamps outside and the windshield are read and shown only (the owner, 2026-12-25): test_car_field_lamps.py
LAMPS_OUTSIDE = ("outside_lamps", "low_beam", "high_beam", "fog_lamp", "running_lamp", "parking_lamp", "license_plate_lamp",
                 "direction_indicator", "hazard_lamps", "brake_lamp", "backup_lamp")
WINDSHIELD = ("wiper", "wiper_drive", "washer_fluid", "windshield_heating")
COUNTS = {"Vehicle.Cabin.HVAC": 31, "Vehicle.Cabin.Door": 44, "Vehicle.Body.Trunk": 10, "Vehicle.Body.Hood": 3, "Vehicle.Cabin.Sunroof": 5,
          "Vehicle.Cabin.RearShade": 3, "Vehicle.Cabin.Seat": 342, "Vehicle.Body.Mirrors": 12, "Vehicle.Cabin.RearviewMirror": 1,
          "Vehicle.Cabin.Light": 43,
          "Vehicle.Body.Lights": 26, "Vehicle.Body.Windshield": 36}


def test_a_covered_branch_is_covered_signal_by_signal():
    """Each branch whole: every signal under it is some row's or is left out with its reason, and no row is of
    another branch. The counts are the catalogue's (IVX-VEH-002 sections 5.1 to 5.5 name the same)."""
    assert FIELD["branches"][:len(COUNTS)] == list(COUNTS)     # the cabin's ten; a branch after them has a test file of its own
    rows = {path for e in FIELD["entities"].values() for _, path in car_field.paths(e)}
    assert not rows & set(FIELD["left_out"])
    covered = rows | set(FIELD["left_out"])
    for branch, count in COUNTS.items():
        under = {p for p in CATALOGUE if p.startswith(branch + ".")}
        assert len(under) == count and under <= covered, branch
    assert len({p for p in covered if any(p.startswith(b + ".") for b in COUNTS)}) == sum(COUNTS.values()) == 556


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
                      "sunroof_shade": "sunroof", "mirror_heating": "mirror", "seat_warmth": "seat", "seat_massage": "seat",
                      **{lamp: "outside_lamps" for lamp in LAMPS_OUTSIDE if lamp != "outside_lamps"}, "wiper_drive": "wiper"}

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
    # the ten movements of a seat: nine are signals (the cushion's sides are two), the cushion's own angle is a gap
    ten = {"position", "height", "tilt", "cushion_length", "cushion_bolster_left", "cushion_bolster_right", "recline", "bolster", "lumbar_height", "lumbar"}
    assert all(seat[n]["type"] == "actuator" for n in ten)
    # of the ten, one is moved from here (the owner, 2026-12-25): back and forward; the others are read and shown
    assert {n for n, p in seat.items() if "deeds" in p} == {"position"} and all(seat[n]["set"] == "never" for n in ten - {"position"})
    assert seat["headrest_height"]["set"] == "never" and list(FIELD["gaps"]) == ["seat.cushion_angle"]

    def invented(field):
        field["gaps"]["seat.tilt"] = "as if it were missing"
    assert planted(invented) == ["gaps: seat.tilt: a row has it"]

    def nowhere(field):
        field["gaps"]["chair.angle"] = ""
    assert planted(nowhere) == ["gaps: chair.angle: 'chair' is no entity here", "gaps: chair.angle: no reason"]

    def pressed(field):
        field["entities"]["seat_restraint"]["properties"]["belted"]["set"] = "yes"
    problems = planted(pressed)
    assert problems[0] == "seat_restraint.belted: set: yes, and no deed of hers moves it"
    assert len(problems) == 7 and all("set: yes, and the catalogue calls it a sensor" in p for p in problems[1:])


def test_what_is_set_on_the_cabins_things_and_what_waits():
    """Part 2.2: a row is set where nothing waits for a ruling. Part 2.3: doors, the trunk, the hood, their locks and
    a seat's ten movements are set too, each on a word of the owner that its entity names; nothing waits any more."""
    climate = {"station", "air_conditioning", "recirculation", "defroster", "cabin_air"}
    waits, acts = {}, {}
    for name, entity in FIELD["entities"].items():
        if (name in climate or name in LAMPS_OUTSIDE or name in WINDSHIELD      # those two: ontology/test_car_field_lamps.py
                or not any(entity["path"].startswith(b + ".") for b in COUNTS)):  # the rest of the car: test_car_field_thiscar.py
            continue
        for p_name, prop in entity["properties"].items():
            if "deeds" in prop:
                acts.setdefault(name, {})[p_name] = prop["deeds"]
            elif prop["set"] != "never":
                waits.setdefault(prop["set"].split(" (")[0], set()).add(name)
    assert waits == {}
    assert acts["window"] == {"position": ["open", "shut"], "switch": ["open", "shut"]}      # a window's position may shut it
    assert acts["sunroof"] == {"switch": ["open", "shut"]}
    for shade in ("window_shade", "sunroof_shade", "rear_shade"):     # a shade begins and ends: it is not opened and shut
        assert acts[shade] == {"position": ["set"], "switch": ["begin", "end"]}, shade
        assert FIELD["entities"][shade]["properties"]["switch"]["says"] == {"begin": "ONE_SHOT_CLOSE", "end": "ONE_SHOT_OPEN"}
    assert acts["seat_warmth"]["whole"] == ["begin", "end", "set", "raise", "lower"] and acts["seat_massage"] == {"level": ["begin", "end", "set", "raise", "lower"], "kind_going": ["set"]}
    assert acts["mirror"] == {"pan": ["set", "raise", "lower"], "tilt": ["set", "raise", "lower"], "yaw": ["set", "raise", "lower"], "folded": ["set"]}
    assert set(acts) == {"window", "window_shade", "sunroof", "sunroof_shade", "rear_shade", "trunk_light", "mirror", "mirror_heating", "rearview_mirror",
                         "ambient_light", "spotlight", "light_bar", "dome_light", "glove_box_light", "seat_warmth", "seat_massage",
                         "door", "door_lock", "trunk", "trunk_lock", "hood", "seat"}


def test_doors_locks_and_a_seat_are_set_on_the_owners_word():
    """Part 2.3. Doors, the trunk and the hood are opened and shut, their locks shut (locked) and opened (unlocked),
    and a seat's ten movements set, because the owner said so (2026-12-25); each entity names the word it stands on.
    A door is shut by the car's one-shot switch only, as a window is. The child lock stays read. Planted: a door set
    on no word; a word that is not there; a word nothing stands on; a word on an entity that sets nothing."""
    e = FIELD["entities"]
    for name in ("door", "trunk", "hood"):
        props = e[name]["properties"]
        assert e[name]["ruled"] == "doors" and props["position"]["deeds"] == ["open"], name
        assert props["stands"]["deeds"] == ["open"], name       # opened by its yes or no too; shut by the one-shot switch only
        assert props["switch"]["deeds"] == ["open", "shut"] and props["switch"]["says"] == {"open": "ONE_SHOT_OPEN", "shut": "ONE_SHOT_CLOSE"}, name
    for name in ("door_lock", "trunk_lock"):
        lock = e[name]["properties"]["stands"]
        assert e[name]["ruled"] == "doors" and lock["deeds"] == ["open", "shut"] and lock["stands"] == {True: "closed", False: "opened"}, name
    assert e["child_lock"]["properties"]["stands"]["set"] == "never" and "ruled" not in e["child_lock"]
    moved = {n: q["deeds"] for n, q in e["seat"]["properties"].items() if "deeds" in q}
    assert e["seat"]["ruled"] == "seat" and moved == {"position": ["set", "raise", "lower"]}
    assert "only move back and forward" in FIELD["ruled"]["seat"]

    def shut_by_a_no(field):
        field["entities"]["trunk"]["properties"]["stands"]["deeds"] = ["open", "shut"]
    assert planted(shut_by_a_no) == ["trunk.stands: it is shut by the car's own one-shot switch only, never by a position or a held switch"]
    assert "operated" in FIELD["ruled"]["doors"] and "nothing in precondition" in FIELD["ruled"]["seat"]
    assert all("2026-12-25" in w for w in FIELD["ruled"].values())
    # his word on a seat is that nothing must hold: the conditions have no row for it; those for a door and a lock are his
    rows = car_field.load(car_field.CONDITIONS)["rows"]
    assert [r["class"] for r in rows] == ["window", "door", "lock", "door", "lock", "closure"] and all(r.get("ruled") for r in rows[1:])

    def no_word(field):
        del field["entities"]["hood"]["ruled"]
    assert planted(no_word) == ["hood: a door that is set (stands, position, switch) and stands on no word of the owner (`ruled`)"]

    def no_such(field):
        field["entities"]["trunk_lock"]["ruled"] = "locks"
    assert planted(no_such) == ["trunk_lock: ruled by 'locks', which is no word in `ruled`"]

    def unused(field):
        field["ruled"]["wipers"] = "as if he had said it"
    assert planted(unused) == ["ruled: 'wipers': no entity stands on it"]

    def idle(field):
        field["entities"]["child_lock"]["ruled"] = "doors"
    assert planted(idle) == ["child_lock: it names a word of the owner and sets nothing"]

    def by_position(field):
        field["entities"]["door"]["properties"]["position"]["deeds"] = ["open", "shut"]
    assert planted(by_position) == ["door.position: it is shut by the car's own one-shot switch only, never by a position or a held switch"]


def test_an_opening_is_shut_by_the_cars_one_shot_switch_only():
    """A window that closes can catch a hand: closing is the car's own one-shot switch, so that its pinch protection
    stays in charge (IVX-VEH-002 section 5.3). Planted: shut by a position; shut by a held switch; a switch that does
    not say its word; a word that is none of the switch's; a word for a deed the row does not have; what is set
    with no deed, and a deed on what is not set."""
    window = FIELD["entities"]["window"]["properties"]
    assert window["switch"]["says"] == {"open": "ONE_SHOT_OPEN", "shut": "ONE_SHOT_CLOSE"}
    # a window may be shut by its position (ivx-controller, 2026-12-25: its own target; the pinch protection is the car's)
    assert window["position"]["deeds"] == ["open", "shut"]
    assert FIELD["entities"]["sunroof"]["properties"]["switch"]["to"] == {"tilted": "TILT_UP"}

    def held_window(field):       # by a switch, a window too is shut by the one-shot word only
        field["entities"]["window"]["properties"]["switch"]["says"]["shut"] = "CLOSE"
    assert planted(held_window) == ["window.switch: it is shut by the car's own one-shot switch only, never by a position or a held switch"]

    def held(field):
        field["entities"]["sunroof"]["properties"]["switch"]["says"]["shut"] = "CLOSE"
    assert planted(held) == ["sunroof.switch: it is shut by the car's own one-shot switch only, never by a position or a held switch"]

    def unsaid(field):
        del field["entities"]["rear_shade"]["properties"]["switch"]["says"]["end"]
    assert planted(unsaid) == ["rear_shade.switch: a switch, and nothing says which of its words is 'end'"]

    def no_word(field):
        field["entities"]["window"]["properties"]["switch"]["says"]["open"] = "ONE_SHOT_UP"
    assert planted(no_word) == ["window.switch: 'ONE_SHOT_UP' is none of its words"]

    def no_extent(field):
        field["entities"]["sunroof"]["properties"]["switch"]["to"] = {"tilted": "TILT"}
    assert planted(no_extent) == ["sunroof.switch: 'TILT' is none of its words"]

    def other_deed(field):
        field["entities"]["rear_shade"]["properties"]["switch"]["says"]["set"] = "OPEN"
    assert planted(other_deed) == ["rear_shade.switch: it says a word for 'set', which is no deed of this row"]

    def no_deed(field):
        del field["entities"]["dome_light"]["properties"]["going"]["deeds"]
    assert planted(no_deed) == ["dome_light.going: set: yes, and no deed of hers moves it"]

    def not_set(field):
        field["entities"]["seat"]["properties"]["headrest_height"]["deeds"] = ["set"]
    assert planted(not_set) == ["seat.headrest_height: it names deeds and is not set"]

    def says_nothing(field):
        del field["entities"]["door"]["properties"]["switch"]["says"]["open"]
    assert planted(says_nothing) == ["door.switch: a switch, and nothing says which of its words is 'open'"]

    def a_shade_opened(field):   # her tables do not apply open to shading
        field["entities"]["rear_shade"]["properties"]["switch"].update(deeds=["open", "end"], says={"open": "ONE_SHOT_OPEN", "end": "ONE_SHOT_OPEN"})
    assert planted(a_shade_opened) == ["rear_shade.switch: the deed 'open' does not apply to the class 'shading'"]


def test_the_conditions_have_no_column_for_a_person_and_the_owners_rows_carry_his_word():
    rows = car_field.load(car_field.CONDITIONS)["rows"]
    assert car_field.states() == ["parked", "started", "driving", "state_unknown"]
    assert car_field.conditions(rows, FIELD, APPLIES) == []                                             # CONTROL
    moving = ["started", "driving", "state_unknown"]                    # not parked is moving (the owner, 2026-12-25)
    assert [(r["deed"], r["class"], r["car"], r["gives"]) for r in rows] == [
        ("open", "window", ["state_unknown"], "refused"),
        ("open", "door", moving, "refused"),                            # a door, the trunk, the hood
        ("open", "lock", moving, "refused"),                            # to unlock
        ("shut", "door", moving, "refused"),                            # read-only while not parked
        ("shut", "lock", moving, "refused"),                            # to lock
        ("open", "closure", moving, "refused")]                         # a flap, as a door: ivx-controller's reading
    assert all("of" not in r for r in rows)                             # he did not part the trunk and the hood from a door
    assert all("Standing but not parked" in r["ruled"] and "Refuse all" in r["ruled"] for r in rows[1:3])
    assert all("doors fully read-only while moving" in r["ruled"] and "reading" not in r["ruled"] for r in rows[3:5])  # his word now
    assert not [r for r in rows if "parked" in r["car"]]                # parked is free for every deed
    good = dict(rows[0])

    def one(**change):
        return car_field.conditions([dict(good, **change)], FIELD, APPLIES)
    for column in ("role", "seat", "person", "who"):
        assert one(**{column: "driver"}) == [f"conditions, row 1: a column '{column}': the conditions have a deed, a class, states of the car and what it gives; "
                                             "none for a person, a seat or a role"], column
    assert one(deed="set") == ["conditions, row 1: the deed 'set' does not apply to the class 'window'"]
    assert one(**{"class": "sunroof"}) == ["conditions, row 1: 'sunroof' is no class of the car's table"]
    assert one(car=["moving"]) == ["conditions, row 1: its states of the car are ['moving'], of ['parked', 'started', 'driving', 'state_unknown']"]
    assert one(car=[]) == ["conditions, row 1: its states of the car are [], of ['parked', 'started', 'driving', 'state_unknown']"]
    assert one(gives="done") == ["conditions, row 1: it gives 'done': a row says refused or asked_only, and what has no row is carried out"]
    assert one(why=" ") == ["conditions, row 1: no reason"]
    assert car_field.conditions([good, dict(good, gives="asked_only")], FIELD, APPLIES) == ["conditions, row 2: a second row for open on window in state_unknown"]
    # narrower than a class, by the table's own things and nothing else: the trunk apart from a door
    word = "the owner, 2027-01-01: his words"
    door = dict(good, deed="open", car=["driving"], ruled=word, **{"class": "door"})
    assert car_field.conditions([dict(door, of=["door", "hood"]), dict(door, of=["trunk"], gives="asked_only")], FIELD, APPLIES) == []
    assert car_field.conditions([dict(door, of=["window"])], FIELD, APPLIES) == ["conditions, row 1: 'window' is no thing of the class 'door' in the car's table"]
    assert car_field.conditions([dict(door, of=["driver"])], FIELD, APPLIES) == ["conditions, row 1: 'driver' is no thing of the class 'door' in the car's table"]
    assert car_field.conditions([dict(door, of=[])], FIELD, APPLIES) == ["conditions, row 1: `of` is a list of things of the class, or is not there"]
    lock = dict(door, deed="shut", **{"class": "lock"})
    assert car_field.conditions([dict(lock, of=["child_lock"])], FIELD, APPLIES) == ["conditions, row 1: no row of 'child_lock' has the deed 'shut'"]
    assert car_field.conditions([door, dict(door, of=["trunk"])], FIELD, APPLIES) == ["conditions, row 2: a second row for open on trunk in driving"]
    assert car_field.conditions([dict(door, of=["trunk"]), door], FIELD, APPLIES) == ["conditions, row 2: a second row for open on door in driving"]
    assert car_field.conditions([dict(door, of=["trunk"]), dict(door, of=["trunk"])], FIELD, APPLIES) == ["conditions, row 2: a second row for open on trunk in driving"]
    # a door, a lock, a seat's place: the owner's, with his words
    for cls, deed in (("door", "open"), ("lock", "open"), ("adjusting", "set")):
        row = dict(good, deed=deed, **{"class": cls})
        assert car_field.conditions([row], FIELD, APPLIES) == [f"conditions, row 1: a condition on '{cls}' is the owner's ruling, and it carries no word of his (`ruled`)"]
        assert car_field.conditions([dict(row, ruled="the owner, 2027-01-01: his words")], FIELD, APPLIES) == []


def test_what_stands_as_it_should_not_has_one_row_on_by_the_owners_word():
    """The list went to the owner before any row was switched on (nina-controller's condition on the plan). He
    switched on one, 2026-12-25: a door opened or ajar while driving. The commit that switches another on changes
    this test with it and names his word in the row."""
    rows = car_field.load(car_field.AMISS)["rows"]
    assert car_field.amiss(rows) == []                                                                  # CONTROL
    assert len(rows) == 4
    on = [r for r in rows if r["on"]]
    assert [(r["class"], r["stands"], r["car"]) for r in on] == [("door", ["opened", "ajar"], ["driving"])]
    assert "2026-12-25" in on[0]["ruled"] and "door open while driving" in on[0]["ruled"]
    assert all("ruled" not in r for r in rows if not r["on"])
    assert car_field.amiss([{k: v for k, v in on[0].items() if k != "ruled"}]) == ["amiss, row 1: it is on without the owner's word in `ruled`"]
    assert car_field.amiss([dict(on[0], on=False)]) == ["amiss, row 1: `ruled` on a row that is off"]
    assert car_field.amiss([dict(rows[0], car=["driving", "state_unknown"])]) == ["amiss, row 1: a state of the car that is not known is never amiss"]
    assert "stands_unknown" not in car_field.standing()                                 # a standing not known stands in no row
    assert {(r["class"], tuple(r["car"])) for r in rows} == {("window", ("parked",)), ("door", ("parked",)), ("door", ("driving",)), ("lock", ("parked",))}
    assert all("ajar" in r["stands"] for r in rows if r["class"] in ("window", "door"))                # tilted is not closed
    good = dict(rows[0])
    assert car_field.amiss([dict(good, **{"class": "lighting"})]) == ["amiss, row 1: 'lighting' is no class of what opens, shuts or locks"]
    assert car_field.amiss([dict(good, stands=["open"])]) == ["amiss, row 1: it stands ['open'], of ['opened', 'closed', 'ajar']"]
    assert car_field.amiss([dict(good, car=["left"])]) == ["amiss, row 1: its states of the car are ['left'], of ['parked', 'started', 'driving', 'state_unknown']"]
    assert car_field.amiss([dict(good, on="later")]) == ["amiss, row 1: `on` is yes or no"]
    assert car_field.amiss([dict(good, seat="row2_left")]) == ["amiss, row 1: a column 'seat': a row has a class, how it stands, states of the car, and whether it is on"]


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
    assert planted(wrong) == ["cabin_air.measured: set: yes, and no deed of hers moves it",
                              "cabin_air.measured (Vehicle.Cabin.HVAC.AmbientAirTemperature): set: yes, and the catalogue calls it a sensor"]

    def with_a_deed(field):   # the same on a thing of a class, with a deed that applies: only the catalogue's kind refuses it
        field["entities"]["child_lock"]["properties"]["stands"].update(set="yes", deeds=["shut"])
        field["entities"]["child_lock"]["ruled"] = "doors"     # even on the owner's word: the catalogue's kind decides
    problems = planted(with_a_deed)
    assert len(problems) == 4 and all(p.endswith("set: yes, and the catalogue calls it a sensor") for p in problems)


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


def test_how_a_thing_is_is_a_yes_or_no_read_with_the_contracts_words():
    """`condition` on a row: which of sound, worn, low, defect, blocked a yes is and which a no (car_things). Planted
    on a lamp's yes or no: one side only; a word that is none of the contract's; on a number; on a row that is set."""
    assert car_field.how_it_is() == ["sound", "worn", "low", "defect", "blocked"]

    def good(field):
        row = field["entities"]["dome_light"]["properties"]["going"]
        row.update(condition={True: "defect", False: "sound"}, set="never"); row.pop("deeds")
    assert planted(good) == []                                                                          # CONTROL

    def one_side(field):
        good(field); field["entities"]["dome_light"]["properties"]["going"]["condition"] = {True: "defect"}
    assert planted(one_side) == ["dome_light.going: `condition` says what yes is and what no is, both"]

    def a_word(field):
        good(field); field["entities"]["dome_light"]["properties"]["going"]["condition"] = {True: "broken", False: "sound"}
    assert planted(a_word) == ["dome_light.going: 'broken' is not how a thing is (sound, worn, low, defect, blocked)"]

    def a_number(field):
        field["entities"]["mirror"]["properties"]["held"]["condition"] = {True: "blocked", False: "sound"}
        field["entities"]["mirror"]["properties"]["held"]["datatype"] = "uint8"
    assert "mirror.held: `condition` is of a yes or no; a number is a reading, and no level is worked out from it here" in planted(a_number)

    def set_too(field):
        field["entities"]["dome_light"]["properties"]["going"]["condition"] = {True: "defect", False: "sound"}
    assert planted(set_too) == ["dome_light.going: how a thing is is read, never set"]


def test_what_is_asked_of_the_owner_is_no_row():
    """What is asked of the owner about a condition and not answered is written down as asked, and read by nobody as
    a condition (ivx-controller, 2026-12-25). The four of that day are answered and are rows now, so the list is
    empty; the form is held on an entry made here. An entry that a row answers is refused, and one that gives."""
    table = car_field.load(car_field.CONDITIONS)
    rows = table["rows"]
    assert table["asked"] == [] and car_field.asked(table["asked"], rows, FIELD, APPLIES) == []       # CONTROL
    entry = {"deed": "open", "class": "window", "car": ["driving"], "question": "may a window be opened while driving?"}
    assert car_field.asked([entry], rows, FIELD, APPLIES) == []
    assert car_field.asked([dict(entry, **{"class": "door"})], rows, FIELD, APPLIES) == ["asked, entry 1: open on door in driving has a row: it is answered"]
    assert car_field.asked([dict(entry, gives="refused")], rows, FIELD, APPLIES) == [
        "asked, entry 1: 'gives': what is asked has a deed, a class, states of the car and the question; it gives nothing"]
    assert car_field.asked([dict(entry, question="")], rows, FIELD, APPLIES) == ["asked, entry 1: no question"]


def test_two_faults_at_once_have_an_order():
    """A thing is exactly one of the contract's conditions; where the car says two, the first of blocked, defect, worn,
    low is given (ivx-controller, 2026-12-25). The order names every word but sound, once."""
    import yaml
    state = yaml.safe_load(open(os.path.join(os.path.dirname(car_field.THINGS), "car_things.yaml"), encoding="utf-8"))["ports"]["state"]
    assert state["order"] == ["blocked", "defect", "worn", "low"]
    assert sorted(state["order"]) == sorted(w for w in car_field.how_it_is() if w != "sound")
