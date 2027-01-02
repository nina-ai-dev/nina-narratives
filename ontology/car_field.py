#!/usr/bin/env python3
"""The car's field held to the signal set: every row of fields/car.yaml against fields/vss.tsv.

    ontology/car_field.py            say what is wrong, or that nothing is; exit 1 on a problem

What it holds (each has a planted fault in test_car_field.py):

  a path a row forms is in the catalogue;
  its kind (sensor, actuator, attribute), datatype, unit, bounds and allowed words are the catalogue's
    (`bounds: vehicle` only where the catalogue gives none);
  what a row lets be set is an actuator in the catalogue;
  a branch the file claims is covered signal by signal: each is some row's, or is left out with a reason (a key
    `X.*` leaves out all under X; a branch may be one signal claimed alone);
  a deed a row names applies to the entity's class in her tables, and a place a row is at is a place of the car;
  a thing that opens, shuts or locks (her classes window, door, lock, shading) can be read as it stands: a yes or
    no with `stands`, or a position whose `ends` the catalogue gives; its words are car_things' family;
  a position of such a thing says what its ends are, or that the vehicle must say it (`ends: vehicle`);
  what a thing is part of is an entity of this file;
  a gap (what a thing has and the catalogue has no signal for) names an entity, is no row, and says why;
  a door or a lock that is set stands on a word of the owner, and every such word is one an entity stands on;
  what is set names its deeds and what names a deed is set; a switch says the word that carries each deed out;
  a window, the sunroof or a door is shut by the car's own one-shot switch and never by a position;
  the conditions (fields/car-conditions.yaml) have a deed, a class, states of the car and what it gives, and no
    column for a person, a seat or a role; a row on a door, a lock or a seat's place carries the owner's ruling;
  what stands as it should not (fields/car-amiss.yaml) names classes that open, shut or lock and how they stand.
"""
import itertools, os, re, sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import model  # noqa: E402
import vss_extract  # noqa: E402

FIELD = os.path.join(HERE, "fields", "car.yaml")
THINGS = os.path.join(os.path.dirname(HERE), "interfaces", "car", "car_things.llp")
STANDING = ("window", "door", "lock", "shading")   # her classes of what opens, shuts or locks
CLOSES_ON_A_HAND = ("window", "door")              # by a switch, shut by the car's own one-shot word only
BY_ITS_SWITCH_ONLY = ("door",)                     # and these by nothing else: no position, no yes or no (a window's position may)
OWNERS = ("door", "lock", "closure", "seat_adjusting")        # a condition on these is the owner's ruling, with his words
ACCESS = ("door", "lock", "closure")                        # what these let be set stands on a word of the owner (`ruled`)
CONDITIONS = os.path.join(HERE, "fields", "car-conditions.yaml")
AMISS = os.path.join(HERE, "fields", "car-amiss.yaml")
STATE = os.path.join(os.path.dirname(HERE), "interfaces", "car", "car_state.llp")


def states():
    return re.search(r"^type car_state \{([^}]*)\}", open(STATE, encoding="utf-8").read(), re.M).group(1).split()


def standing():
    """How a thing can stand, as the car's contract has it, without its unknown."""
    members = re.search(r"^type stands \{([^}]*)\}", open(THINGS, encoding="utf-8").read(), re.M).group(1).split()
    return [m for m in members if not m.endswith("_unknown")]


def how_it_is():
    """How a thing can be (sound, worn, low, defect, blocked), as the car's contract has it, without its unknown."""
    members = re.search(r"^type condition \{([^}]*)\}", open(THINGS, encoding="utf-8").read(), re.M).group(1).split()
    return [m for m in members if not m.endswith("_unknown")]


def load(path=FIELD):
    return yaml.safe_load(open(path, encoding="utf-8"))


def signals(field):
    return vss_extract.read(os.path.join(HERE, "fields", field["signals"]))[0]


def applying():
    """{(deed, class)} as her tables say it: a deed that applies to a class applies to every class under it."""
    up = {}
    for name in ("facts.llp", "car.llp"):              # her tree, and the classes only a car has
        for c, d in model.facts_of(os.path.join(HERE, "classes", name)).get("sub_class", ()):
            up.setdefault(c, set()).add(d)
    stated = {tuple(r) for r in model.facts_of(os.path.join(HERE, "behavior", "activity", "facts.llp")).get("applies", ())}

    def above(c):
        seen, todo = {c}, [c]
        while todo:
            for p in up.get(todo.pop(), ()):
                if p not in seen:
                    seen.add(p)
                    todo.append(p)
        return seen
    return lambda deed, cls: any((deed, k) in stated for k in above(cls))


def spots(at):
    """What an entity's `at` stands for: one binding of its placeholders for each place it can be at."""
    if not isinstance(at, dict):
        return [{}]
    keys = list(at)
    return [dict(zip(keys, combo)) for combo in itertools.product(*(at[k] for k in keys))]


def paths(entity):
    """Every signal an entity's rows form: (property, path)."""
    for spot in spots(entity.get("at")):
        for name, prop in (entity.get("properties") or {}).items():
            leaf = str(prop.get("leaf", "")).format(**spot)
            yield name, entity["path"].format(leaf=leaf, **spot)


def number(text):
    return float(text) if text != "" else None


def problems(field, catalogue, applies=None):
    applies = applies or applying()
    out, taken, taken_words = [], set(), set()
    places = field.get("places") or {}
    known = (set(places.get("whole", [])) | set(places.get("ends", [])) | set(places.get("sides", [])) | set(places.get("rows", []))
             | set(places.get("in_a_row", [])))
    stood, how = standing(), how_it_is()
    spelled = places.get("spelled") or {}
    for e_name, entity in (field.get("entities") or {}).items():
        at = entity.get("at")
        for word in ([at] if isinstance(at, str) else [w for ws in (at or {}).values() for w in ws]):
            place = spelled.get(word, word)
            if place not in known and place not in ("driver_side", "passenger_side"):
                out.append(f"{e_name}: '{word}' is no place of the car")
        word, sets = entity.get("ruled"), [n for n, q in (entity.get("properties") or {}).items() if str(q.get("set")) in ("True", "yes")]
        if word is not None and not str((field.get("ruled") or {}).get(word) or "").strip():
            out.append(f"{e_name}: ruled by '{word}', which is no word in `ruled`")
        if word is not None and not sets:
            out.append(f"{e_name}: it names a word of the owner and sets nothing")
        if word is None and sets and entity.get("class") in ACCESS:
            out.append(f"{e_name}: a {entity['class']} that is set ({', '.join(sets)}) and stands on no word of the owner (`ruled`)")
        taken_words.add(word)
        whole = entity.get("part_of")
        if whole is not None and (whole not in field["entities"] or whole == e_name):
            out.append(f"{e_name}: part of '{whole}', which is no other entity here")
        told = False
        for p_name, prop in (entity.get("properties") or {}).items():
            for deed in prop.get("deeds") or []:
                if "class" not in entity or not applies(deed, entity["class"]):
                    out.append(f"{e_name}.{p_name}: the deed '{deed}' does not apply to the class '{entity.get('class')}'")
            is_set, deeds, says = str(prop.get("set")) in ("True", "yes"), prop.get("deeds") or [], prop.get("says") or {}
            if is_set and not deeds:
                out.append(f"{e_name}.{p_name}: set: yes, and no deed of hers moves it")
            if deeds and not is_set:
                out.append(f"{e_name}.{p_name}: it names deeds and is not set")
            for deed, word in list(says.items()) + [(None, w) for w in (prop.get("to") or {}).values()]:
                if deed is not None and deed not in deeds:
                    out.append(f"{e_name}.{p_name}: it says a word for '{deed}', which is no deed of this row")
                if word not in (prop.get("words") or []):
                    out.append(f"{e_name}.{p_name}: '{word}' is none of its words")
            for deed in deeds:
                if prop.get("words") and deed in ("open", "shut", "begin", "end") and deed not in says:
                    out.append(f"{e_name}.{p_name}: a switch, and nothing says which of its words is '{deed}'")
                switch_only = prop.get("words") or entity.get("class") in BY_ITS_SWITCH_ONLY
                if deed == "shut" and entity.get("class") in CLOSES_ON_A_HAND and switch_only and not str(says.get("shut", "")).startswith("ONE_SHOT_"):
                    out.append(f"{e_name}.{p_name}: it is shut by the car's own one-shot switch only, never by a position or a held switch")
            words = list((prop.get("stands") or {}).values()) + (list(prop["ends"].values()) if isinstance(prop.get("ends"), dict) else [])
            for word in words:
                if word not in stood:
                    out.append(f"{e_name}.{p_name}: '{word}' is not how a thing stands ({', '.join(stood)})")
            if "stands" in prop and sorted(str(k).lower() for k in prop["stands"]) != ["false", "true"]:
                out.append(f"{e_name}.{p_name}: `stands` says what yes is and what no is, both")
            told = told or "stands" in prop or isinstance(prop.get("ends"), dict)
            if "condition" in prop:
                said = prop["condition"] if isinstance(prop["condition"], dict) else {}
                if sorted(str(k).lower() for k in said) != ["false", "true"]:
                    out.append(f"{e_name}.{p_name}: `condition` says what yes is and what no is, both")
                for word in said.values():
                    if word not in how:
                        out.append(f"{e_name}.{p_name}: '{word}' is not how a thing is ({', '.join(how)})")
                if prop.get("datatype") != "boolean":
                    out.append(f"{e_name}.{p_name}: `condition` is of a yes or no; a number is a reading, and no level is worked out from it here")
                if "deeds" in prop:
                    out.append(f"{e_name}.{p_name}: how a thing is is read, never set")
            if entity.get("class") in STANDING and prop.get("unit") == "percent":
                ends = prop.get("ends")
                if ends is None:
                    out.append(f"{e_name}.{p_name}: a position of a thing that opens and shuts, and nothing says what its ends are (`ends`)")
                elif ends != "vehicle" and not isinstance(ends, dict):
                    out.append(f"{e_name}.{p_name}: `ends` is a table from a value to how it stands, or 'vehicle', not '{ends}'")
                elif isinstance(ends, dict) and isinstance(prop.get("bounds"), list):
                    low, high = prop["bounds"]
                    for value in ends:
                        if not (low is None or value >= low) or not (high is None or value <= high):
                            out.append(f"{e_name}.{p_name}: its end {value} is outside its bounds {prop['bounds']}")
        if entity.get("class") in STANDING and not told:
            out.append(f"{e_name}: nothing here tells how it stands (a yes or no with `stands`, or a position with its `ends`)")
        for p_name, path in paths(entity):
            prop, row = entity["properties"][p_name], catalogue.get(path)
            where = f"{e_name}.{p_name} ({path})"
            if row is None:
                out.append(f"{where}: no such signal in the catalogue")
                continue
            taken.add(path)
            for key, said in (("type", prop.get("type")), ("datatype", prop.get("datatype")), ("unit", prop.get("unit", ""))):
                if (said or "") != row[key]:
                    out.append(f"{where}: {key} is '{row[key]}' in the catalogue, '{said or ''}' here")
            if sorted(prop.get("words") or []) != sorted(row["allowed"]):
                out.append(f"{where}: the allowed words are {row['allowed']} in the catalogue, {prop.get('words') or []} here")
            low, high, bounds = number(row["min"]), number(row["max"]), prop.get("bounds")
            if isinstance(bounds, list):
                if [low, high] != [None if b is None else float(b) for b in bounds]:
                    out.append(f"{where}: the bounds are {row['min'] or 'none'} to {row['max'] or 'none'} in the catalogue, {bounds} here")
            elif low is not None or high is not None:
                out.append(f"{where}: the catalogue has bounds ({row['min']} to {row['max']}), here '{bounds}'")
            elif bounds not in ("vehicle", "none"):
                out.append(f"{where}: bounds must be a pair, 'vehicle' or 'none', not '{bounds}'")
            setting = str(prop.get("set"))
            if setting in ("True", "yes") and row["type"] != "actuator":
                out.append(f"{where}: set: yes, and the catalogue calls it a {row['type']}")
            if setting not in ("True", "yes", "never") and not setting.startswith("ask"):
                out.append(f"{where}: set must be yes, never or ask ..., not '{setting}'")
    for word in field.get("ruled") or {}:
        if word not in taken_words:
            out.append(f"ruled: '{word}': no entity stands on it")
    for gap, why in (field.get("gaps") or {}).items():
        e, _, prop = gap.partition(".")
        if e not in field["entities"]:
            out.append(f"gaps: {gap}: '{e}' is no entity here")
        elif prop in (field["entities"][e].get("properties") or {}):
            out.append(f"gaps: {gap}: a row has it")
        if not str(why or "").strip():
            out.append(f"gaps: {gap}: no reason")
    left = field.get("left_out") or {}
    whole = [path[:-1] for path in left if path.endswith(".*")]      # a key `X.*`: every signal under X, with one reason
    for path, why in left.items():
        if path.endswith(".*"):
            under = [p for p in catalogue if p.startswith(path[:-1])]
            if not under:
                out.append(f"left_out: {path}: nothing under it in the catalogue")
            for p in under:
                if p in taken:
                    out.append(f"left_out: {path}: a row takes {p} as well")
        else:
            if path not in catalogue:
                out.append(f"left_out: {path}: no such signal in the catalogue")
            if path in taken:
                out.append(f"left_out: {path}: a row takes it as well")
        if not str(why or "").strip():
            out.append(f"left_out: {path}: no reason")
    for branch in field.get("branches") or []:                       # a branch, or one signal that is claimed alone
        under = [p for p in catalogue if p == branch or p.startswith(branch + ".")]
        if not under:
            out.append(f"branches: {branch}: nothing under it in the catalogue")
        for path in under:
            if path not in taken and path not in left and not any(path.startswith(w) for w in whole):
                out.append(f"branches: {path} is under {branch}, in no row and not left out")
    for path in taken:
        if not any(path == b or path.startswith(b + ".") for b in field.get("branches") or []):
            out.append(f"{path}: its branch is not among `branches`")
    side = (places.get("driver_side") or {})
    if side:
        row = catalogue.get(side.get("signal"))
        if row is None:
            out.append(f"places.driver_side: {side.get('signal')}: no such signal in the catalogue")
        elif sorted(side.get("is") or {}) != sorted(row["allowed"]):
            out.append(f"places.driver_side: the catalogue's words are {row['allowed']}, here {sorted(side.get('is') or {})}")
    for m_name, mode in (field.get("modes") or {}).items():
        for kept in mode.get("keeps") or []:
            e, _, p = kept.partition(".")
            if p not in ((field["entities"].get(e) or {}).get("properties") or {}):
                out.append(f"modes.{m_name}: keeps '{kept}', which is no property of an entity here")
    return out


def conditions(rows, field, applies=None):
    """The conditions' rows held to their form: what is wrong with them."""
    applies, out, seen = applies or applying(), [], {}
    family = states()
    for i, row in enumerate(rows or [], 1):
        where = f"conditions, row {i}"
        extra = sorted(set(row) - {"deed", "class", "of", "car", "gives", "why", "ruled"})
        if extra:
            out.append(f"{where}: a column '{extra[0]}': the conditions have a deed, a class, states of the car and what it gives; "
                       "none for a person, a seat or a role")
        things = row.get("of")
        if things is not None:
            if not isinstance(things, list) or not things:
                out.append(f"{where}: `of` is a list of things of the class, or is not there")
                things = None
            else:
                for thing in things:
                    entity = (field.get("entities") or {}).get(thing)
                    if entity is None or entity.get("class") != row.get("class"):
                        out.append(f"{where}: '{thing}' is no thing of the class '{row.get('class')}' in the car's table")
                    elif row.get("deed") not in [d for q in entity["properties"].values() for d in q.get("deeds") or []]:
                        out.append(f"{where}: no row of '{thing}' has the deed '{row.get('deed')}'")
        if row.get("class") not in field["classes"]:
            out.append(f"{where}: '{row.get('class')}' is no class of the car's table")
        elif not applies(row.get("deed"), row["class"]):
            out.append(f"{where}: the deed '{row.get('deed')}' does not apply to the class '{row['class']}'")
        car = row.get("car") or []
        if not car or [c for c in car if c not in family]:
            out.append(f"{where}: its states of the car are {car}, of {family}")
        if row.get("gives") not in ("refused", "asked_only"):
            out.append(f"{where}: it gives '{row.get('gives')}': a row says refused or asked_only, and what has no row is carried out")
        if not str(row.get("why") or "").strip():
            out.append(f"{where}: no reason")
        if row.get("class") in OWNERS and not str(row.get("ruled") or "").strip():
            out.append(f"{where}: a condition on '{row.get('class')}' is the owner's ruling, and it carries no word of his (`ruled`)")
        for state in car:              # one answer for a deed on a thing in a state: a row for the class covers its things
            key = (row.get("deed"), row.get("class"), state)
            for thing in things or ["*"]:
                had = seen.setdefault(key, set())
                if thing in had or "*" in had or (thing == "*" and had):
                    out.append(f"{where}: a second row for {row.get('deed')} on {row.get('class') if thing == '*' else thing} in {state}")
                had.add(thing)
    return out


def asked(entries, rows, field, applies=None):
    """What is asked of the owner about the conditions and not answered: held to the conditions' form, and never a row."""
    applies, out, family = applies or applying(), [], states()
    ruled = {(r.get("deed"), r.get("class"), s) for r in rows or [] for s in r.get("car") or []}
    for i, e in enumerate(entries or [], 1):
        where = f"asked, entry {i}"
        extra = sorted(set(e) - {"deed", "class", "of", "car", "question"})
        if extra:
            out.append(f"{where}: '{extra[0]}': what is asked has a deed, a class, states of the car and the question; it gives nothing")
        if e.get("class") not in field["classes"] or not applies(e.get("deed"), e.get("class")):
            out.append(f"{where}: the deed '{e.get('deed')}' does not apply to the class '{e.get('class')}' of the car's table")
        if not e.get("car") or [s for s in e.get("car") or [] if s not in family]:
            out.append(f"{where}: its states of the car are {e.get('car')}, of {family}")
        if not str(e.get("question") or "").strip():
            out.append(f"{where}: no question")
        for s in e.get("car") or []:
            if (e.get("deed"), e.get("class"), s) in ruled:
                out.append(f"{where}: {e.get('deed')} on {e.get('class')} in {s} has a row: it is answered")
    return out


def amiss(rows):
    """The rows of what stands as it should not, held to their form."""
    out, family, stood = [], states(), standing()
    for i, row in enumerate(rows or [], 1):
        where = f"amiss, row {i}"
        extra = sorted(set(row) - {"class", "stands", "car", "on", "ruled"})
        if extra:
            out.append(f"{where}: a column '{extra[0]}': a row has a class, how it stands, states of the car, and whether it is on")
        if row.get("class") not in STANDING:
            out.append(f"{where}: '{row.get('class')}' is no class of what opens, shuts or locks")
        if not row.get("stands") or [w for w in row.get("stands") or [] if w not in stood]:
            out.append(f"{where}: it stands {row.get('stands')}, of {stood}")
        if not row.get("car") or [c for c in row.get("car") or [] if c not in family]:
            out.append(f"{where}: its states of the car are {row.get('car')}, of {family}")
        if not isinstance(row.get("on"), bool):
            out.append(f"{where}: `on` is yes or no")
        if "state_unknown" in (row.get("car") or []):
            out.append(f"{where}: a state of the car that is not known is never amiss")
        if row.get("on") is True and not str(row.get("ruled") or "").strip():
            out.append(f"{where}: it is on without the owner's word in `ruled`")
        if row.get("on") is False and "ruled" in row:
            out.append(f"{where}: `ruled` on a row that is off")
    return out


def main():
    field = load()
    found = problems(field, signals(field))
    table = load(CONDITIONS)
    found += conditions(table.get("rows"), field) + asked(table.get("asked"), table.get("rows"), field) + amiss(load(AMISS).get("rows"))
    for line in found:
        print(line)
    n = sum(1 for e in field["entities"].values() for _ in paths(e))
    print(f"car field: {len(field['entities'])} entities, {n} signals in rows, {len(field.get('left_out') or {})} left out, "
          f"{len(found)} problem{'s' if len(found) != 1 else ''}")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
