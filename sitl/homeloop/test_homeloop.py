"""The closed loop on the fake Home Assistant in the process (methodology/HOME-MODEL.md §9): the names, and every
case of cases.py on each reference home. A running Home Assistant runs the same cases by hand (README.md)."""
import sys
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import discover as D  # noqa: E402
import instance as I  # noqa: E402
import naming as N  # noqa: E402
from cases import Cases  # noqa: E402
from fake import FakeHA  # noqa: E402
from home_loop import Loop  # noqa: E402


def home(name):
    return FakeHA(yaml.safe_load((HERE / 'homes' / (name + '.yaml')).read_text()))


def empty_fact_tables_ground():
    """metispy before 2a957cf could not ground a declared predicate with no fact (an empty home's tables)."""
    from metis.kernel.horn import FactTable
    try:
        FactTable([]).narrowest({0: 'x'})
        return True
    except IndexError:
        return False


def test_a_part_is_lower_case_ascii_with_one_underscore_between_words():
    assert N.part('Living  Room', 'room') == 'living_room'
    assert N.part('Bucătărie de vară', 'room') == 'bucatarie_de_vara'
    assert N.part('Straße (oben)', 'room') == 'strasse_oben'
    assert N.part('  ', 'room') == 'room'
    assert N.part('日本', 'device') == 'device'      # nothing of it is ASCII: its type's word (and a finding if two)


def test_a_device_does_not_say_its_room_twice():
    n = N.Names()
    assert N.device_name(n, 'Living room light', 'living_room', 'Living room', 'light') == 'living_room_light'
    assert N.device_name(n, 'Garage', 'ground_garage', 'Garage', 'door') == 'ground_garage_door'        # named as its room: its kind
    assert N.device_name(n, 'Garage garage side door', 'ground_garage', 'Garage', 'door') == 'ground_garage_side_door'
    assert N.device_name(n, 'Upper bedroom lamp', 'upper_bedroom', 'Bedroom', 'light') == 'upper_bedroom_lamp'
    assert N.device_name(n, 'Robot socket', None, '', 'switch') == 'robot_socket'                       # no room: its own words


def test_a_name_is_an_identifier_and_no_word_of_the_rules():
    n = N.Names()
    assert N.room_name(n, '2nd bedroom') == 'room_2nd_bedroom'            # an identifier begins with a letter
    assert N.room_name(n, '2nd bedroom', 'upper') == 'upper_2nd_bedroom'  # with its floor in front it does
    assert N.device_name(n, 'Light', None, '', 'light') == 'device_light'  # `light` is a kind
    assert N.device_name(n, 'On', None, '', 'switch') == 'device_on'
    assert not N.check(n.taken)


def test_two_things_of_one_name_are_told_apart_and_reported():
    n = N.Names()
    a = N.device_name(n, 'Bedroom lamp', 'bedroom', 'Bedroom', 'light')
    b = N.device_name(n, 'Bedroom lamp', 'bedroom', 'Bedroom', 'light')
    assert (a, b) == ('bedroom_lamp', 'bedroom_lamp_2')
    assert len(n.findings) == 1 and 'bedroom_lamp_2' in n.findings[0]


def test_the_house_by_name():
    h = D.discover(home('house').registries())
    assert not D.naming_checks(h)
    assert list(h['floors']) == ['ground', 'upper']
    assert 'upper_2nd_bedroom' in h['rooms'] and 'bucatarie_de_vara' in h['rooms']     # on no floor: no floor in its name
    d = h['devices']
    assert d['ground_living_room_light']['kind'] == 'light' and d['ground_living_room_light']['room'] == 'ground_living_room'
    assert d['ground_garage_door']['kind'] == 'door'                       # a cover of the garage class
    assert d['upper_bedroom_blinds']['kind'] == 'shade'
    assert d['upper_bedroom_dehumidifier']['kind'] == 'dehumidifier'
    # one Home Assistant device with two main features is two of hers, the second by its own name
    assert d['ground_living_room_ceiling_fan']['kind'] == 'fan' and d['ground_living_room_ceiling_fan_light']['kind'] == 'light'
    assert d['ground_living_room_ceiling_fan']['device_id'] == d['ground_living_room_ceiling_fan_light']['device_id']
    assert d['ground_hall_porch_socket']['device_id'] is None             # an entity with no device
    assert d['device_light']['room'] == 'nowhere'
    assert h['settings']['ground_living_room_diffuser_intensity']['device'] == 'ground_living_room_diffuser'
    assert {u['entity'] for u in h['unmodelled']} == {'sensor.living_room_diffuser_oil_left', 'sensor.hall_thermometer'}
    assert h['rooms']['ground_kitchen']['presence'] == 'binary_sensor.kitchen_presence'   # a room's reading, no device
    assert h['rooms']['ground_garage']['presence'] is None
    assert 'halt' in d['ground_living_room_curtain']['can'] and 'halt' not in d['upper_bedroom_blinds']['can']
    assert 'living room light' in d['ground_living_room_light']['words']
    assert 'garage door' in d['ground_garage_door']['words']               # the room's only door


def test_a_home_of_one_floor_or_none_has_no_floor_in_its_names():
    for name in ('flat', 'one_floor'):
        h = D.discover(home(name).registries())
        assert sorted(h['rooms']) == ['bedroom', 'living_room'], name
        assert sorted(h['devices']) == ['bedroom_fan', 'bedroom_light', 'living_room_light'], name
        assert not D.naming_checks(h)


def test_the_instance_is_the_names_and_static_facts(tmp_path):
    h = D.discover(home('flat').registries())
    src = I.text(h)
    assert 'type device {living_room_light bedroom_light bedroom_fan no_device}.' in src
    assert 'in(bedroom_fan, bedroom).' in src and 'is(bedroom_fan, fan).' in src
    assert 'can(bedroom_fan, level).' in src and 'lacks(bedroom_light, level).' in src
    assert 'r1' not in src.split() and 'l1' not in src.split()             # no pool
    b = I.build(h, tmp_path)
    # the grounding is linear in the devices: every rule's variables are tied by a static fact
    big = dict(h, devices={('%s_%d' % (n, i)): d for i in range(20) for n, d in h['devices'].items()})
    assert I.build(big, tmp_path / 'big')['events'] < 21 * b['events']


@pytest.mark.parametrize('name', ['house', 'flat', 'one_floor', 'empty'])
def test_the_closed_loop(name, tmp_path):
    if name == 'empty' and not empty_fact_tables_ground():
        pytest.skip('metispy before 2a957cf: a declared predicate with no fact does not ground')
    rows = Cases(Loop(home(name), tmp_path)).run()
    wrong = ['%s: %s' % (r['case'], r['got']) for r in rows if not r['ok']]
    assert not wrong, '\n'.join(wrong)
    assert len(rows) >= {'house': 250, 'flat': 45, 'one_floor': 45, 'empty': 8}[name]


def test_the_named_workspace_is_what_the_reference_house_generates():
    """workspaces/named (the big SITL's: its instance, its maps) is generated; a stale copy is caught here."""
    import workspace
    for path, text in workspace.files().items():
        assert path.read_text() == text, '%s is stale: python3 sitl/homeloop/workspace.py' % path
    m = __import__('json').loads((workspace.WS / 'world/home.map.json').read_text())
    assert 'ground_kitchen_ceiling_light' in m['lights'] and m['lights']['ground_kitchen_ceiling_light']['room'] == 'ground_kitchen'
    assert not any(k in m['lights'] or k in m['rooms'] for k in ('l1', 'r1'))         # the world's map by name: no pool
    assert m['radar']['ground_kitchen'] == 'binary_sensor.kitchen_presence'


def test_the_cases_can_fail(tmp_path):
    """The control: a carrier that calls the wrong service is caught by the cases (the readings come from Home
    Assistant, not from the rules' belief)."""
    import kinds
    old = kinds.SERVICE['turn_on']
    kinds.SERVICE['turn_on'] = 'turn_off'
    try:
        rows = Cases(Loop(home('flat'), tmp_path)).run()
    finally:
        kinds.SERVICE['turn_on'] = old
    assert any(not r['ok'] and r['case'].endswith(' on') for r in rows)
