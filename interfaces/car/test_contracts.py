"""The car world's three contracts, held to their form.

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
import contracts as world_contracts   # noqa: E402  (the checker of interfaces/world: the same schema)

METISC = os.environ.get("METISC", "")
CONTRACTS = world_contracts.load(HERE)
NAMES = ("car_cabin", "car_signals", "car_state")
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
        assert c["owner"] == "world" and c["contract"], c["family"]


def test_read_only_nothing_denotes_a_deed():
    for name, c in CONTRACTS.items():
        assert c["commands"] == {} and c["receipts"] == {"via": "none"} and c["edges"] == [], name
        words = set(re.findall(r"[a-z_]+", re.sub(r"%.*", "", (HERE / f"{name}.llp").read_text())))
        assert not words & {"set", "command", "actuate", "write", "request", "target", "open", "close", "start", "stop"}, name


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
    assert set(types("car_signals")["quality"]) == {"temperature", "noise", "light", "freshness"}


def test_the_driving_units_car_state_is_the_contracts():
    """Her director's driving unit declares the family itself (two programs, until the unit includes the contract)."""
    driving = (ROOT / "ontology" / "policy" / "driving" / "facts.llp").read_text() + (ROOT / "ontology" / "policy" / "driving" / "driving.llp").read_text()
    m = re.search(r"^type car_state \{([^}]*)\}", driving, re.M)
    assert m and m.group(1).split() == types("car_state")["car_state"]
    assert re.search(r"^pred car\(car_state\)", driving, re.M) and declared("car_state") == {"car": ["car_state"]}
    assert "invariant one_car_state (car) : 1." in driving and "invariant one_car_state (car) : 1." in (HERE / "car_state.llp").read_text()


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
    names = sorted({t for n in NAMES for m in re.finditer(r"^types \(([^)]*)\)\.", (HERE / f"{n}.llp").read_text(), re.M) for t in m.group(1).split()})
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
    assert sorted(o["skills"]) == ["cabin", "cabin_air"] and not set(o["skills"]) & set(providers.ontology()["skills"])
    table = yaml.safe_load(open(car))
    for name, skill in table["skills"].items():
        assert not skill.get("deeds"), f"{name}: a skill in a car carries no deed"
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
    for spoil in (lambda t: t["skills"]["cabin_air"].update(deeds=[["pause", "cooling"]]),
                  lambda t: t["skills"]["cabin_air"].update(classes=["teleporting"]),
                  lambda t: t["carriers"].append({"skill": "home", "quality": "humidity", "sphere": "here"})):
        bad = yaml.safe_load(open(car))
        spoil(bad)
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "p.yaml").write_text(yaml.safe_dump(bad))
            assert providers.table_flaws(providers.ontology(table=str(Path(tmp, "p.yaml")))) != []
