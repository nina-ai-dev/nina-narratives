"""The closed loop on the fake Home Assistant in the process (methodology/HOME-MODEL.md §9): what the provider tells
the world, the names the world gives, the one image for every home, and every case of cases.py on each reference
home. A running Home Assistant runs the same cases by hand (README.md)."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import discover as D  # noqa: E402
from cases import Cases, naming  # noqa: E402
from fake import FakeHA  # noqa: E402
from home_loop import Loop, image, metisc  # noqa: E402

HOMES = ['house', 'flat', 'one_floor', 'empty']


def home(name):
    return FakeHA(yaml.safe_load((HERE / 'homes' / (name + '.yaml')).read_text()))


def names(loop):
    """{handle: its Named} of the home the loop's world found."""
    return {n['handle']: n for n in loop.discover()['found']['names']}


def test_the_provider_says_what_each_thing_is_and_gives_no_name():
    p = D.discover(home('house').registries())
    h = p['home']
    assert [f['name'] for f in h['floors']] == ['Ground', 'Upper']
    by = {d['entity']: d for d in h['devices']}
    assert by['cover.garage']['kind'] == 'door'                            # a cover of the garage class
    assert by['cover.bedroom_blinds']['kind'] == 'shade'
    assert 'halt' in by['cover.living_room_curtain']['can'] and 'halt' not in by['cover.bedroom_blinds']['can']
    # one Home Assistant device with two main features is two of hers
    fan, lamp = p['things']['fan.ceiling_fan'], p['things']['light.ceiling_fan_light']
    assert fan['device_id'] == lamp['device_id'] and (fan['kind'], lamp['kind']) == ('fan', 'light')
    assert {s['name'] for d in h['devices'] for s in d['settings']} >= {'Intensity', 'Scent'}
    assert {u['entity'] for u in p['unmodelled']} == {'sensor.living_room_diffuser_oil_left'}
    rooms = {r['name']: r for r in h['rooms']}
    assert rooms['Kitchen']['presence'] == 'binary_sensor.kitchen_presence'   # a room's reading, no device
    assert (rooms['Hall']['temperature'], rooms['Hall']['humidity']) == ('sensor.hall_thermometer', 'sensor.hall_thermometer_humidity')
    assert 'presence' not in rooms['Garage']
    assert not any('handle' in x for x in h['floors'] + h['rooms'] + h['devices'])     # the names are the world's



def test_a_windows_contact_reads_window_open():
    """As the plugin's discovery (nina-ha-plugin TestAWindowsContactReadsWindowOpen): a binary_sensor of device class
    window is a sensor of its room that reads window_open, never ordered. CONTROL: a door's contact is unmodelled."""
    reg = {'areas': [{'area_id': 'kitchen', 'name': 'Kitchen'}],
           'devices': [{'id': 'w', 'area_id': 'kitchen', 'name': 'Kitchen window'}, {'id': 'd', 'area_id': 'kitchen', 'name': 'Back door'}],
           'entities': [{'id': 'e-w', 'entity_id': 'binary_sensor.kitchen_window', 'device_id': 'w'},
                        {'id': 'e-d', 'entity_id': 'binary_sensor.back_door', 'device_id': 'd'}],
           'states': [{'entity_id': 'binary_sensor.kitchen_window', 'state': 'off', 'attributes': {'device_class': 'window'}},
                      {'entity_id': 'binary_sensor.back_door', 'state': 'off', 'attributes': {'device_class': 'door'}}]}
    p = D.discover(reg)
    [d] = p['home']['devices']
    assert (d['entity'], d['kind'], d['read']) == ('binary_sensor.kitchen_window', 'sensor', {'window_open': {'on': 'on', 'off': 'off'}})
    assert (d['can'], d['modes'], d['levels']) == ([], {}, {})
    assert {u['entity'] for u in p['unmodelled']} == {'binary_sensor.back_door'}

def test_a_thermostat_measures_its_room():
    """As the plugin's discovery (nina-ha-plugin TestAThermostatMeasuresItsRoom, and the reference home thermostat,
    which both read): a climate whose state reports current_temperature and current_humidity declares them as what it
    measures of its room; its target stays its level. CONTROLS: a thermostat that reports none declares none; the
    boiler's water is never its room's; the bedroom's thermometer stays the room's own reading."""
    p = D.discover(home('thermostat').registries())
    by = {d['entity']: d for d in p['home']['devices']}
    assert by['climate.heating']['measures'] == {'temperature': 'current_temperature', 'humidity': 'current_humidity'}
    assert by['climate.heating']['levels']['temperature']['from'] == 'temperature'
    assert by['climate.bedroom_heating']['measures'] == {'temperature': 'current_temperature'}
    assert 'measures' not in by['climate.hall_heating']
    assert 'measures' not in by['water_heater.boiler']
    rooms = {r['name']: r for r in p['home']['rooms']}
    assert rooms['Bedroom']['temperature'] == 'sensor.bedroom_thermometer' and 'temperature' not in rooms['Living room']


def test_the_world_names_the_house(tmp_path):
    loop = Loop(home('house'), tmp_path)
    found = loop.discover()['found']
    assert not naming(found)
    n = {x['handle']: x for x in found['names']}
    assert n['upper_bedroom_lamp']['in'] == 'upper_bedroom' and n['upper_bedroom']['in'] == 'upper'
    assert n['ground_garage_door']['class'] == 'door'                      # named as its room: its kind
    assert 'upper_2nd_bedroom' in n and 'bucatarie_de_vara' in n           # on no floor: no floor in its name
    assert n['ground_living_room_diffuser_intensity']['in'] == 'ground_living_room_diffuser'
    assert n['ground_living_room_ceiling_fan']['class'] == 'fan' and n['ground_living_room_ceiling_fan_light']['class'] == 'light'
    assert loop.find('garage door') == loop.find('ground_garage_door')  # the room's only door
    # two lamps of one name in one room: the second is told apart, and it is a finding for the home's owner
    assert n['upper_bedroom_lamp_2']['class'] == 'light' and len(found['findings']) == 1 and 'upper_bedroom_lamp_2' in found['findings'][0]


@pytest.mark.parametrize('name', ['flat', 'one_floor'])
def test_a_home_of_one_floor_or_none_has_no_floor_in_its_names(name, tmp_path):
    n = names(Loop(home(name), tmp_path))
    assert sorted(h for h, x in n.items() if x['class'] == 'room') == ['bedroom', 'living_room']
    assert sorted(h for h, x in n.items() if x['class'] not in ('room', 'floor')) == ['bedroom_fan', 'bedroom_light', 'living_room_light']


def test_the_image_is_one_for_every_home_and_names_none():
    """No machine compiles: the rules are one ground image, built once. Nothing of a home is in the program."""
    src = '\n'.join(line for line in (HERE / 'home_devices.llp').read_text().splitlines() if not line.lstrip().startswith('%'))
    for word in ('bedroom', 'kitchen', 'lamp', 'ground_', 'upper_'):
        assert word not in src, word
    r = subprocess.run([metisc(), '--wire', str(HERE / 'home_devices.llp')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    events = [line for line in r.stdout.splitlines() if line.startswith('E')]
    acts = home_acts(src)
    assert by_act(events, acts) == [], 'a rule over an act is not one event for each of home_act'
    # a rule over an act is one event for each act (its world's, metis-worlds home.Acts), and the rest are the
    # rules of no act: 18 (a dark mode's two among them, step 7). With 8 acts that was 74; the siren's and the
    # alarm's own four (2639374) made it 102.
    over = {rule_of(e) for e in events if act_of(e)}
    assert len(events) == len(over) * len(acts) + 18 == image()['events']


def home_acts(src):
    """The constants of the card's closed type home_act."""
    return re.search(r'^type home_act \{([^}]*)\}\.', src, re.M).group(1).split()


def rule_of(event):
    return event.split()[4].split('[')[0]


def act_of(event):
    m = re.search(r'\[(?:[^]]*,)?A=(\w+)', event.split()[4])
    return m and m.group(1)


def by_act(events, acts):
    """The rules over an act whose events are not exactly one for each act: (rule, the acts it has)."""
    got = {}
    for e in events:
        if act_of(e):
            got.setdefault(rule_of(e), []).append(act_of(e))
    return [(r, a) for r, a in sorted(got.items()) if sorted(a) != sorted(acts)]


def test_a_rule_over_an_act_is_one_event_for_each_act():
    """CONTROL for the count above: an act missing from the type, or one the rules have that the type lacks, is a
    rule out of step (the count is derived, so a wrong set of acts must not pass unseen)."""
    src = (HERE / 'home_devices.llp').read_text()
    r = subprocess.run([metisc(), '--wire', str(HERE / 'home_devices.llp')], capture_output=True, text=True)
    events = [line for line in r.stdout.splitlines() if line.startswith('E')]
    acts = home_acts(src)
    assert {'sound', 'silence', 'arm', 'disarm', 'turn_on'} <= set(acts)
    assert by_act(events, acts) == []
    assert by_act(events, [a for a in acts if a != 'disarm']) and by_act(events, acts + ['ring'])


@pytest.mark.parametrize('name', HOMES)
def test_the_closed_loop(name, tmp_path):
    rows = Cases(Loop(home(name), tmp_path)).run()
    wrong = ['%s: %s' % (r['case'], r['got']) for r in rows if not r['ok']]
    assert not wrong, '\n'.join(wrong)
    assert len(rows) >= {'house': 300, 'flat': 60, 'one_floor': 60, 'empty': 10}[name]


def test_the_named_workspace_is_the_closed_loops_package_and_the_reference_house():
    """workspaces/named (the big SITL's) runs the same program, and its house is what the provider finds: a stale
    copy is caught here."""
    ws = HERE.parent.parent / 'workspaces/named'
    assert (ws / 'domains/home/home_devices.llp').resolve() == (HERE / 'home_devices.llp').resolve()
    assert json.loads((ws / 'world/house.discovered.json').read_text()) == D.found(home('house')), \
        'stale: python3 sitl/homeloop/discover.py sitl/homeloop/homes/house.yaml > workspaces/named/world/house.discovered.json'
    m = json.loads((ws / 'world/home.map.json').read_text())
    assert not m['lights'] and not m['rooms'] and not m['radar']           # nothing of the home in the world's genesis
    mine, theirs = (yaml.safe_load(p.read_text()) for p in (HERE / 'domain.yaml', ws / 'domains/home/domain.yaml'))
    assert all(mine[k] == theirs[k] for k in ('beliefs', 'levels', 'commands'))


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


def test_the_subject_spec_is_the_programs():
    """subject.yaml (the running host's spec) takes what the program has: its occurrences are the home_event type,
    its deeds' rules are the manifest's commands, its arrivals and outcomes are predicates of the program."""
    spec = yaml.safe_load((HERE / 'subject.yaml').read_text())
    src = (HERE / 'home_devices.llp').read_text()
    assert spec['occurrences'] == re.search(r'^type home_event \{([^}]*)\}', src, re.M).group(1).split()
    assert sorted(spec['deeds']) == sorted(yaml.safe_load((HERE / 'domain.yaml').read_text())['commands'])
    # her member (devices/devices) is the same package in her composition
    assert sorted(spec['deeds']) == sorted(yaml.safe_load((HERE.parent.parent / 'devices/devices/domain.yaml').read_text())['commands'])
    for p in spec['arrivals'] + spec['outcomes']:
        assert re.search(r'^pred %s\(' % p, src, re.M), p
    card = yaml.safe_load((HERE / 'intent.yaml').read_text())
    assert set(card['outcomes']) == set(spec['outcomes'])
    acts = re.search(r'^type home_act \{([^}]*)\}', src, re.M).group(1).split()
    assert all(r['atom'] == 'cmd(%s)' % r['act'] and r['act'] in acts for r in card['map'])
