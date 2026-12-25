#!/usr/bin/env python3
"""The car's field held to the signal set: every row of fields/car.yaml against fields/vss.tsv.

    ontology/car_field.py            say what is wrong, or that nothing is; exit 1 on a problem

What it holds (each has a planted fault in test_car_field.py):

  a path a row forms is in the catalogue;
  its kind (sensor, actuator, attribute), datatype, unit, bounds and allowed words are the catalogue's
    (`bounds: vehicle` only where the catalogue gives none);
  what a row lets be set is an actuator in the catalogue;
  a branch the file claims is covered signal by signal: each is some row's, or is left out with a reason;
  a deed a row names applies to the entity's class in her tables, and a place a row is at is a place of the car;
  a thing that opens, shuts or locks (her classes window, door, lock, shading) can be read as it stands: a yes or
    no with `stands`, or a position whose `ends` the catalogue gives; its words are car_things' family;
  a position of such a thing says what its ends are, or that the vehicle must say it (`ends: vehicle`);
  what a thing is part of is an entity of this file.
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


def standing():
    """How a thing can stand, as the car's contract has it, without its unknown."""
    members = re.search(r"^type stands \{([^}]*)\}", open(THINGS, encoding="utf-8").read(), re.M).group(1).split()
    return [m for m in members if not m.endswith("_unknown")]


def load(path=FIELD):
    return yaml.safe_load(open(path, encoding="utf-8"))


def signals(field):
    return vss_extract.read(os.path.join(HERE, "fields", field["signals"]))[0]


def applying():
    """{(deed, class)} as her tables say it: a deed that applies to a class applies to every class under it."""
    up = {}
    for c, d in model.facts_of(os.path.join(HERE, "classes", "facts.llp")).get("sub_class", ()):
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
    out, taken = [], set()
    places = field.get("places") or {}
    known = (set(places.get("whole", [])) | set(places.get("ends", [])) | set(places.get("sides", [])) | set(places.get("rows", []))
             | set(places.get("in_a_row", [])))
    stood = standing()
    spelled = places.get("spelled") or {}
    for e_name, entity in (field.get("entities") or {}).items():
        at = entity.get("at")
        for word in ([at] if isinstance(at, str) else [w for ws in (at or {}).values() for w in ws]):
            place = spelled.get(word, word)
            if place not in known and place not in ("driver_side", "passenger_side"):
                out.append(f"{e_name}: '{word}' is no place of the car")
        whole = entity.get("part_of")
        if whole is not None and (whole not in field["entities"] or whole == e_name):
            out.append(f"{e_name}: part of '{whole}', which is no other entity here")
        told = False
        for p_name, prop in (entity.get("properties") or {}).items():
            for deed in prop.get("deeds") or []:
                if "class" not in entity or not applies(deed, entity["class"]):
                    out.append(f"{e_name}.{p_name}: the deed '{deed}' does not apply to the class '{entity.get('class')}'")
            words = list((prop.get("stands") or {}).values()) + (list(prop["ends"].values()) if isinstance(prop.get("ends"), dict) else [])
            for word in words:
                if word not in stood:
                    out.append(f"{e_name}.{p_name}: '{word}' is not how a thing stands ({', '.join(stood)})")
            if "stands" in prop and sorted(str(k).lower() for k in prop["stands"]) != ["false", "true"]:
                out.append(f"{e_name}.{p_name}: `stands` says what yes is and what no is, both")
            told = told or "stands" in prop or isinstance(prop.get("ends"), dict)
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
    left = field.get("left_out") or {}
    for path, why in left.items():
        if path not in catalogue:
            out.append(f"left_out: {path}: no such signal in the catalogue")
        if path in taken:
            out.append(f"left_out: {path}: a row takes it as well")
        if not str(why or "").strip():
            out.append(f"left_out: {path}: no reason")
    for branch in field.get("branches") or []:
        under = [p for p in catalogue if p.startswith(branch + ".")]
        if not under:
            out.append(f"branches: {branch}: nothing under it in the catalogue")
        for path in under:
            if path not in taken and path not in left:
                out.append(f"branches: {path} is under {branch}, in no row and not left out")
    for path in taken:
        if not any(path.startswith(b + ".") for b in field.get("branches") or []):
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


def main():
    field = load()
    found = problems(field, signals(field))
    for line in found:
        print(line)
    n = sum(1 for e in field["entities"].values() for _ in paths(e))
    print(f"car field: {len(field['entities'])} entities, {n} signals in rows, {len(field.get('left_out') or {})} left out, "
          f"{len(found)} problem{'s' if len(found) != 1 else ''}")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
