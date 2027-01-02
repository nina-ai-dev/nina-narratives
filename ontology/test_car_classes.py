"""The classes only a car has (classes/car.llp, from domains/vehicle by tools/cut.py's @beside): a plugin's port can name
them, no other image knows of them, each has its public alignment, and a seat is never said as a mirror is."""
import copy
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(HERE / 'tools')]
import car_field  # noqa: E402
import check  # noqa: E402
import cut  # noqa: E402
import ports  # noqa: E402

CAR = (HERE / 'classes/car.llp').read_text()
CLASSES = [c for body in re.findall(r'^type \w+ < \w+ \{([^}]*)\}', CAR, re.M) for c in body.split()]
DIRECTOR = ROOT / 'workspaces/car/domains/director/director.llp'
PORT = '''catalog vocab_port 1.
include "ontology/port/terms.llp".
type brake_pad < individual {front_pad}.
type gauge < individual {coolant_gauge}.
type slide < individual {driver_slide}.
type inlet_bolt < individual {front_bolt}.
is_a(X, braking) :- X : brake_pad.
is_a(X, engine_cooling) :- X : gauge.
is_a(X, seat_adjusting) :- X : slide.
is_a(X, cable_lock) :- X : inlet_bolt.
type vocab_verb < offered {bolt_shut}.
type vocab_command < command {shut_bolt}.
does(bolt_shut, shut, X) :- X : inlet_bolt.
fits(bolt_shut).
runs(bolt_shut, shut_bolt).
'''


def rows(tmp_path, text):
    (tmp_path / 'port.llp').write_text(text)
    return ports.compiled(tmp_path)


def test_a_plugins_port_names_a_cars_system_its_cable_lock_and_a_seats_place(tmp_path):
    got = rows(tmp_path, PORT)
    for kind, cls in (('brake_pad', 'braking'), ('gauge', 'engine_cooling'), ('slide', 'seat_adjusting'), ('inlet_bolt', 'cable_lock')):
        assert re.search(rf'^h (\*{kind}|\w+) {cls}$', got, re.M), got
    with pytest.raises(ValueError, match='spoiler_lift'):                # CONTROL: what is no class of hers is refused
        rows(tmp_path, PORT.replace('is_a(X, braking)', 'is_a(X, spoiler_lift)'))


def test_no_port_offers_a_deed_of_driving(tmp_path):
    """Pace, lane and direction are the driver's alone (policy/helm asks who is at the wheel): a plugin's verb is no way
    past that, for no deed of hers applies to these classes. Its rows may still name one: what is told of it is no deed."""
    offer = PORT.replace('does(bolt_shut, shut, X) :- X : inlet_bolt.', 'does(bolt_shut, %s, %s).').replace('fits(bolt_shut).\n', '')
    rows(tmp_path, offer % ('shut', 'cable_lock'))                       # CONTROL
    for deed, thing in (('raise', 'driving_pace'), ('begin', 'left_lane_change'), ('begin', 'right_turn'), ('begin', 'overtaking'), ('end', 'driving_on')):
        with pytest.raises(ValueError, match='bolt_shut'):
            rows(tmp_path, offer % (deed, thing))


def includes(path, seen=None):
    """Every file a program is made of, its own included."""
    seen = {} if seen is None else seen
    path = Path(os.path.realpath(path))
    if path in seen or not path.exists():
        return seen
    seen[path] = True
    for name in re.findall(r'^\s*include "([^"]+)"', path.read_text(), re.M) + \
            [m for line in path.read_text().splitlines() for m in re.findall(r'include "([^"]+)"', line.split('%')[0])]:
        for base in (path.parent, ROOT, ROOT / 'cognition'):
            if (base / name).exists():
                includes(base / name, seen)
                break
    return seen


def test_no_image_but_the_cars_has_them():
    """They are no `ported` classes: an image's director lists the ported classes it dropped, so a new one would move
    every image. Every program of every other composition is read, and none includes the file; the car's does."""
    car = HERE / 'classes/car.llp'
    assert car in includes(DIRECTOR)                                     # CONTROL
    programs = [p for d in ('workspaces', 'devices', 'cognition', 'plugins') for p in (ROOT / d).rglob('*.llp')
                if 'build' not in p.parts and p.name not in ('port.llp', 'car.llp') and ROOT / 'workspaces/car' not in p.parents]
    assert len(programs) > 50 and any('ontology.llp' in str(f) for p in programs for f in includes(p))
    assert [str(p) for p in programs if car in includes(p)] == []
    hers = (HERE / 'classes/facts.llp').read_text()
    assert not [c for c in CLASSES if re.search(rf'\b{c}\b', hers)]


def test_they_are_the_cuts_and_a_class_of_hers_may_not_lean_on_them(tmp_path):
    files, problems, report = cut.files()
    assert not problems and set(CLASSES) <= report['nina']['cut']
    assert files['classes/car.llp'] == CAR and files['classes/facts.llp'] == (HERE / 'classes/facts.llp').read_text()
    # planted: a system left in the tree every image reads, while the group above it is the car's alone
    for d in ('base', 'domains', 'policy', 'logic', 'cuts'):
        os.makedirs(tmp_path / d, exist_ok=True)
    subprocess.run(['cp', '-r', *(str(HERE / d) for d in ('base', 'domains', 'policy', 'logic', 'cuts', 'layers')), str(tmp_path)], check=True)
    p = tmp_path / 'cuts/nina/cut'
    p.write_text(p.read_text().replace('car_system vehicle_system braking', 'car_system vehicle_system').replace('@ported standing_open', '@ported standing_open braking'))
    _, problems, _ = cut.files(str(tmp_path))
    assert problems == ['cuts/nina: @beside: braking: what is said of it names a class of another file']


def test_each_has_its_public_alignment(monkeypatch, capsys):
    assert set(CLASSES) <= set(check.type_terms(str(HERE), car=True)['class'])
    assert check.check_alignment(str(HERE)), capsys.readouterr().out
    terms = check.type_terms(str(HERE), car=True)
    terms['class'] = terms['class'] + ['spoiler_lift']                   # CONTROL: a class nobody aligned
    monkeypatch.setattr(check, 'type_terms', lambda root, car: terms)
    assert not check.check_alignment(str(HERE)) and 'class.spoiler_lift' in capsys.readouterr().out


def seats_said_as_mirrors(field):
    """A thing of the cabin's seats whose class is the mirrors', which her rules let a word move."""
    return [n for n, e in field['entities'].items() if e.get('class') == 'adjusting' and '.Seat.' in e['path']]


def test_a_seats_place_has_a_class_of_its_own_in_the_field_and_only_a_hand_moves_it():
    field = car_field.load()
    assert seats_said_as_mirrors(field) == []
    assert [n for n, e in field['entities'].items() if e.get('class') == 'seat_adjusting'] == ['seat']
    assert {n for n, e in field['entities'].items() if e.get('class') == 'adjusting'} == {'mirror', 'rearview_mirror'}
    planted = copy.deepcopy(field)
    planted['entities']['seat']['class'] = 'adjusting'
    assert seats_said_as_mirrors(planted) == ['seat']                    # CONTROL
    hand = re.sub(r'%.*', '', (HERE / 'policy/referent/facts.llp').read_text())
    assert re.findall(r'\bhand_only\((\w+)\)', hand) == ['seat_adjusting', 'vehicle_system']


def test_nothing_carries_a_seats_deed_out_whichever_way_it_comes():
    """Every atom of hers by which a deed goes out, or is asked about first, is taken back for a class a hand moves."""
    rules = re.sub(r'%.*', '', (HERE / 'policy/referent/referent.llp').read_text())
    taken = set(re.findall(r':\s*(\w+)\(D, K\) \* by_hand\(K\) \* applying\(D, K\)\s*-o', rules))
    assert taken == {'go', 'held', 'doubt', 'release', 'release_always', 'propose', 'suggest', 'retry_open', 'once_more'}
