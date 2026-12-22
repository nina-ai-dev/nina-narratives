"""Each thing a port can get wrong is found, by the compiler or by ports.check (the good port is the control)."""
import copy
import os
import re
import shutil
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ports  # noqa: E402

LIGHTS = os.path.join(HERE, 'testdata', 'lights', 'lights')   # the retired lights, frozen (testdata/lights/README.md)


def compiled(tmp_path, *changes):
    """What the compiler says of the lights' port, changed."""
    shutil.copytree(LIGHTS, tmp_path / 'lights')
    f = tmp_path / 'lights' / 'port.llp'
    s = f.read_text()
    for a, b in changes:
        assert a in s, a
        s = s.replace(a, b, 1)
    f.write_text(s)
    try:
        return ports.compiled(f.parent)
    except ValueError as e:
        return str(e)


def test_the_lights_port_is_right(tmp_path):
    assert compiled(tmp_path) == open(os.path.join(LIGHTS, 'port.rows')).read()
    assert ports.check(ports.read(LIGHTS), LIGHTS) == []


@pytest.mark.parametrize('was, now, says', [
    ('stands_for(lamp, broad, lighting)', 'stands_for(lamp, broad, chandelier)', "'chandelier' is not a class"),
    ('stands_for(lamp, broad, lighting).', '', 'no row of stands_for'),
    ('does(on, begin, lighting)', 'does(on, remove, lighting)', "'on' (type lights_verb) has no row of fits"),
    ('does(on, begin, lighting).', '', "'on' (type lights_verb) has no row of does"),
    ('does(on, begin, lighting).', 'does(on, begin, lighting). does(on, end, lighting).', "'on' (type lights_verb) has 2 rows of does"),
    ('measures(present, presence,', 'measures(present, mode,', "'mode' is not a quality"),
    ('measures(present, presence, here,', 'measures(present, presence, upstairs,', "'upstairs' is not a sphere"),
    ('measures(present, presence, here, high)', 'measures(present, presence, here, cold)', "'cold' is not a level"),
    ('does(on, begin, lighting).', 'does(on, begin, lighting). filled(on, device, lamp).', 'is not a'),
])
def test_the_compiler_finds_each_mistake(tmp_path, was, now, says):
    got = compiled(tmp_path, (was, now))
    assert says in got, got


def wrong(edit, folder=LIGHTS):
    b = copy.deepcopy(ports.read(LIGHTS))
    edit(b)
    return '; '.join(ports.check(b, folder))


def test_what_stands_in_other_files_is_checked_too():
    assert "its card has ['OFF']" in wrong(lambda b: b['offers'].pop('OFF'))
    assert "its port ['DIM']" in wrong(lambda b: b['offers'].update(DIM={'deed': 'lower', 'class': 'lighting'}))
    reading = {'quality': 'light', 'sphere': 'here', 'level': 'high'}
    assert 'illuminance measures something' in wrong(lambda b: b['observes'].update(illuminance=reading))
    assert "light_on: a device's own state" in wrong(lambda b: b['observes'].update(light_on=reading))


def test_which_verb_her_proposal_means():
    night = {'where': {'speed': 'night'}}

    def why(**offers):
        return '; '.join(ports.check({'kind': 'x', 'observes': {}, 'own': {}, 'offers': {
            v: {'deed': 'set', 'class': 'airing', **o} for v, o in offers.items()}}, LIGHTS))
    never = 'could never mean it'
    assert why(A={'default': True}, B=night) == '' and why(A={}) == '' and why(A={'hers': False}, B={}) == ''   # the controls
    assert 'the usual one is hers' in why(A={'default': True, **night}, B={})
    assert 'the usual one is hers' in why(A={'default': True, 'hers': False})
    assert 'told by the same' in why(A={'default': True}, B={'default': True})
    assert 'told by the same' in why(A=night, B=night)
    assert never in why(A={}, B=night)


def test_the_order_is_the_one_written():
    """A reader that takes the first that fits takes the first written: the rows themselves are sorted."""
    assert list(ports.read(os.path.join(HERE, '..', 'devices', 'timers'))['offers'])[:2] == ['SET', 'ALARM']


def test_every_domains_rows_are_its_ports():
    for f in ports.everywhere():
        assert (f / 'port.rows').read_text() == ports.compiled(f), f


ADAPTERS = os.path.join(HERE, 'testdata', 'adapters')   # two unrelated adapters as ports (testdata/adapters/README.md)


def adapter_compiled(tmp_path, name, row):
    """What the compiler says of an adapter's port with one row taken out."""
    shutil.copytree(os.path.join(ADAPTERS, name), tmp_path / name)
    f = tmp_path / name / 'port.llp'
    s = f.read_text()
    assert row in s, row
    f.write_text(s.replace(row, '', 1))
    try:
        return ports.compiled(f.parent)
    except ValueError as e:
        return str(e)


def test_two_unrelated_adapters_said_as_ports():
    """The controls for the two tests below: each says what its ontology.yaml said, and nothing is wrong with it."""
    tuya, kitchen = (ports.read(os.path.join(ADAPTERS, a)) for a in ('tuya', 'kitchen'))
    assert tuya['offers']['on'] == {'deed': 'begin', 'class': 'function', 'cmd': 'tuya_control', 'by': {'action': 'on'}}
    assert tuya['offers']['off']['by'] == {'action': 'off'} and tuya['offers']['lamp_dim']['class'] == 'lighting'
    assert tuya['own']['docs_read']['reads'] == 'document' and tuya['signs'] == {'speed': 'airing'}
    assert tuya['provides'] == {'home': ['lighting']}
    assert kitchen['own']['kitchen_readings'].get('hosted') and kitchen['own']['kitchen_told'].get('hosted')
    assert kitchen['own']['recipes_read']['reads'] == 'recipe'
    assert kitchen['values'] == {'temperature': {'quality': 'temperature', 'sphere': 'here'}}
    assert kitchen['observes']['at_hob']['level'] == 'high' and kitchen['provides'] == {'provisioning': ['recipe']}
    for a, b in (('tuya', tuya), ('kitchen', kitchen)):
        assert ports.check(b, os.path.join(ADAPTERS, a)) == [], a
    # a port written before these rows (the lights) reads as before
    assert not any(ports.read(LIGHTS)[k] for k in ('values', 'signs', 'provides'))


@pytest.mark.parametrize('name, row, says', [
    ('tuya', 'is_a(X, function) :- X : tuya_scenter.', 'individuals'),   # a kind of device with no class of hers
    ('tuya', 'signs(speed, airing).', 'observing'),                       # a sensor that tells her world nothing
    ('tuya', 'provides(home, lighting).', 'providing'),                   # a skill provided for nothing
    ('kitchen', 'reads_as(temperature, temperature, here).', 'observing'),
    ('kitchen', 'provides(provisioning, recipe).', 'providing'),
    ('contacts', 'signs(lock_contact, standing_open).', 'observing'),     # a contact that tells her world nothing
])
def test_a_port_missing_a_required_row_is_refused(tmp_path, name, row, says):
    got = adapter_compiled(tmp_path, name, row)
    assert not got.startswith('#') and says in got, got


def mistaken(name, edit):
    b = copy.deepcopy(ports.read(os.path.join(ADAPTERS, name)))
    edit(b)
    return '; '.join(ports.check(b, os.path.join(ADAPTERS, name)))


def test_what_an_adapter_says_is_checked_too():
    on, off = lambda b: b['offers']['on'], lambda b: b['offers']['off']
    assert 'on: says its command\'s action, and runs no command' in mistaken('tuya', lambda b: on(b).pop('cmd'))
    assert 'off: shares tuya_control with on, and no value' in mistaken('tuya', lambda b: off(b).pop('by'))
    assert 'says the same for it as for another' in mistaken('tuya', lambda b: off(b).update(by={'action': 'on'}))
    assert 'speed: tells her world in 2 ways' in mistaken('tuya', lambda b: (
        b['values'].update(speed={'quality': 'temperature', 'sphere': 'here'}), b['tells']['speed'].append('reads_as')))
    assert 'home: recipe is not that skill\'s' in mistaken('tuya', lambda b: b['provides']['home'].append('recipe'))
    assert 'cooking: not one of her skills' in mistaken('tuya', lambda b: b['provides'].update(cooking=['recipe']))
    own = lambda b: b['own']   # noqa: E731
    assert 'one or the other' in mistaken('kitchen', lambda b: own(b)['kitchen_told'].update(reads='recipe'))
    assert 'its host.yaml names no such tool' in mistaken('kitchen', lambda b: own(b)['recipes_read'].update(hosted=True))
    assert 'temperature: temperature outside' not in mistaken('kitchen', lambda b: None)
    noisy = {'quality': 'noise', 'sphere': 'here'}
    assert 'temperature: noise here has no way into her world' in mistaken('kitchen', lambda b: b['values'].update(temperature=noisy))
    assert 'at_hob: noise here has no way' in mistaken('kitchen', lambda b: b['observes']['at_hob'].update(noisy))


def test_a_deed_reaches_a_contact_at_the_parts_its_port_says():
    """Two unrelated providers: a mail draft reaches a contact's mail, a chat send their WhatsApp; a port written
    without the row reaches any part (the lights: no reaches). A part that is not hers is refused: her host could not
    match it (CONTROL: the same port with a part of hers compiles, above)."""
    mail, chat = (ports.read(os.path.join(ADAPTERS, a)) for a in ('mail', 'chat'))
    assert mail['offers']['draft']['reaches'] == ['mail'] and chat['offers']['chat_send']['reaches'] == ['whatsapp']
    assert not any(o.get('reaches') for o in ports.read(LIGHTS)['offers'].values())
    for a in ('mail', 'chat'):
        assert ports.check(ports.read(os.path.join(ADAPTERS, a)), os.path.join(ADAPTERS, a)) == [], a


def test_a_part_that_is_not_hers_is_refused(tmp_path):
    shutil.copytree(os.path.join(ADAPTERS, 'chat'), tmp_path / 'chat')
    f = tmp_path / 'chat' / 'port.llp'
    f.write_text(f.read_text().replace('reaches(chat_send, whatsapp).', 'reaches(chat_send, telegram).'))
    with pytest.raises(ValueError):
        ports.compiled(f.parent)


def test_a_migrated_ports_kind_with_no_class_is_refused(tmp_path):
    """CONTROL for the ports migrated to device types (plugin-writing 4c): music's player with its is_a taken out is
    refused by the compiler, never guessed; as it stands it compiles to its rows."""
    music = os.path.join(HERE, '..', 'devices', 'music')
    shutil.copytree(music, tmp_path / 'music')
    f = tmp_path / 'music' / 'port.llp'
    s = f.read_text()
    row = 'is_a(X, music) :- X : music_player.\n'
    assert row in s and ports.compiled(f.parent) == open(os.path.join(music, 'port.rows')).read()
    f.write_text(s.replace(row, ''))
    with pytest.raises(ValueError) as e:
        ports.compiled(f.parent)
    assert 'music_player' in str(e.value) and 'individuals' in str(e.value), e.value


HA = os.path.join(HERE, 'port', 'ha.llp')
HA_PORT = 'catalog t_port 1.\ninclude "ontology/port/ha.llp".\ntype t_verb < offered {on}.\ndoes(on, begin, X) :- X : ha_light.\n'


def ha_rows(tmp_path, ha_text=None):
    """A port over Home Assistant's tree (ontology/port/ha.llp, or that text in its place): its rows, or the refusal."""
    (tmp_path / 't').mkdir()
    (tmp_path / 't' / 'port.llp').write_text(HA_PORT)
    if ha_text is None:
        return ports.compiled(tmp_path / 't')
    was = open(HA).read()
    try:
        open(HA, 'w').write(ha_text)
        return ports.compiled(tmp_path / 't')
    finally:
        open(HA, 'w').write(was)


def test_every_leaf_of_has_tree_is_one_class_of_hers(tmp_path):
    """HA's tree (slice 1 of the HA alignment): each leaf, a type with members, says exactly one is_a; a domain with
    device classes is a base with none. The interface individuals holds, and ports.rows reads every leaf's class."""
    got = ha_rows(tmp_path)
    leaves = sorted(x.split()[1] for x in got.splitlines() if x.startswith('T ha_') and x.split()[3] == 'open')
    under = lambda pred: [x for x in got.split('\nH ' + pred + '\n', 1)[1].split('\nH ', 1)[0].splitlines()]  # noqa: E731
    isa = sorted(x.split()[1][1:] for x in under('is_a') if x.startswith('h *ha_'))
    assert leaves == isa and len(leaves) > 30, (leaves, isa)
    bases = {x.split()[1] for x in got.splitlines() if x.startswith('T ha_') and x.split()[3] == 'base'}
    assert {'ha_entity', 'ha_climate', 'ha_cover', 'ha_switch', 'ha_media_player'} <= bases, bases
    ports.rows(got)


def test_a_leaf_with_two_classes_is_refused(tmp_path):
    """CONTROL: a leaf of HA's tree with a second is_a is refused by the compiler, never one of the two taken."""
    s = open(HA).read()
    row = 'is_a(X, airing) :- X : ha_fan.'
    assert row in s
    with pytest.raises(ValueError) as e:
        ha_rows(tmp_path, s.replace(row, row + '  is_a(X, cooling) :- X : ha_fan.'))
    assert "'ha_fan' gives 2 rows of is_a" in str(e.value), e.value


CLOSURE_PORT = ('catalog t_port 1.\ninclude "ontology/port/ha.llp".\n'
                'type t_verb < offered {open_garage shut_garage open_valve shut_valve open_window}.\n'
                'does(open_garage, open, X) :- X : ha_cover_garage.\ndoes(shut_garage, shut, X) :- X : ha_cover_garage.\n'
                'does(open_valve, open, X) :- X : ha_valve_water.\ndoes(shut_valve, shut, X) :- X : ha_valve_water.\n'
                'does(open_window, open, X) :- X : ha_cover_window.\n')


def test_open_waits_on_a_door_and_on_a_valve(tmp_path):
    """Slice 2 of the HA alignment (closure): a garage door and a water valve, two unrelated kinds of HA's tree, are
    under closure (the door by her class door, the valve directly). Opening either is lasting, so it waits for a yes, and
    shutting it is mild: closure's rows only, no row of the door's or the valve's own. CONTROL: a window's open (an
    opening, not a closure) is mild."""
    import check
    (tmp_path / 't').mkdir()
    (tmp_path / 't' / 'port.llp').write_text(CLOSURE_PORT)
    does = {r[0]: (r[1], r[2]) for r in ports.rows(ports.compiled(tmp_path / 't'))['does']}
    assert does['open_valve'] == ('open', 'closure') and does['open_garage'] == ('open', 'door'), does
    root = str(tmp_path / 'onto')
    shutil.copytree(HERE, root, ignore=shutil.ignore_patterns('testdata', '__pycache__', 'trial', 'scenarios'))
    bwd, _ = check.schema(root)
    got, _ = check.extents(root, check.ORDER, ['lastingly', 'milding'], bwd)
    lasting, mild = {tuple(r) for r in got['lastingly']}, {tuple(r) for r in got['milding']}
    for verb in ('open_garage', 'open_valve'):
        assert does[verb] in lasting and does[verb] not in mild, (verb, does[verb])
    for verb in ('shut_garage', 'shut_valve', 'open_window'):
        assert does[verb] in mild and does[verb] not in lasting, (verb, does[verb])


def test_open_and_closed_two_kinds_each():
    """HA alignment slice 7 (§4.10), at the port: a window's contact signs airing and a fan does it; a lock's contact
    and a garage door's contact sign standing_open, and each is shut by its own verb on a class of hers under closure,
    the class her row ends_by(standing_open, shut, closure) names. Her rules see one occurrence; the kinds are here."""
    c = ports.read(os.path.join(ADAPTERS, 'contacts'))
    assert ports.check(c, os.path.join(ADAPTERS, 'contacts')) == []
    assert c['signs'] == {'window_contact': 'airing', 'lock_contact': 'standing_open', 'garage_contact': 'standing_open'}
    assert (c['offers']['on']['deed'], c['offers']['on']['class']) == ('begin', 'airing')
    assert (c['offers']['off']['deed'], c['offers']['off']['class']) == ('end', 'airing')
    shut = {v: o['class'] for v, o in c['offers'].items() if o['deed'] == 'shut'}
    assert shut == {'lock': 'lock', 'close': 'door'}
    tree = open(os.path.join(HERE, 'classes', 'facts.llp')).read()
    up = dict(re.findall(r'sub_class\((\w+), (\w+)\)', tree))
    def above(k):
        while k in up:
            k = up[k]
            yield k
    assert all('closure' in above(k) for k in shut.values()), shut
    assert 'phenomenon' in above('standing_open') and 'occurrence' in above('standing_open')
    facts = open(os.path.join(HERE, 'behavior', 'activity', 'facts.llp')).read()
    assert 'ends_by(standing_open, shut, closure).' in facts and 'without(rest, standing_open).' in facts


def test_a_kind_is_known_by_the_plugins_own_name_for_it(tmp_path):
    """known_as: the plugin's own name for one of its kinds, as its discovery says it of a device (a tuya category, a
    Home Assistant domain), so her host declares each device by its kind (metis-runtime ontolink Bridge.KnownAs). Per
    kind, as is_a is; two unrelated kinds, the lamp and the scenter, each with its own label. CONTROLS: said of the
    type's name, not of its members, it is refused (a type is no individual); so is a label on her own class, and a
    label the port did not declare."""
    def with_rows(*rows):
        shutil.copytree(os.path.join(ADAPTERS, 'tuya'), tmp_path / 'tuya', dirs_exist_ok=True)
        f = tmp_path / 'tuya' / 'port.llp'
        f.write_text(open(os.path.join(ADAPTERS, 'tuya', 'port.llp')).read() + '\n'.join(rows) + '\n')
        try:
            return ports.compiled(f.parent)
        except ValueError as e:
            return 'refused: ' + str(e)
    labels = 'type tuya_label < label {light diffuser}.'
    got = with_rows(labels, 'known_as(X, light) :- X : tuya_lamp.', 'known_as(X, diffuser) :- X : tuya_scenter.')
    assert 'h *tuya_lamp light' in got and 'h *tuya_scenter diffuser' in got, got
    assert with_rows(labels, 'known_as(tuya_lamp, light).').startswith('refused'), 'a type name'
    assert with_rows(labels, 'known_as(lighting, light).').startswith('refused'), 'her own class'
    assert with_rows('known_as(X, light) :- X : tuya_lamp.').startswith('refused'), 'a label not declared'


def test_a_humidifier_humidifies_and_a_dehumidifier_dries(tmp_path):
    """Slice 3 of the HA alignment: HA's humidifier, by its device class, is humidifying or dehumidifying; a port's
    begin on each is that class's. CONTROL: an unclassed humidifier has no leaf, so a port naming it is refused."""
    port = ('catalog t_port 1.\ninclude "ontology/port/ha.llp".\ntype t_verb < offered {wet dry}.\n'
            'does(wet, begin, X) :- X : ha_humidifier_humidifier.\ndoes(dry, begin, X) :- X : ha_humidifier_dehumidifier.\n')
    (tmp_path / 't').mkdir()
    (tmp_path / 't' / 'port.llp').write_text(port)
    does = {r[0]: (r[1], r[2]) for r in ports.rows(ports.compiled(tmp_path / 't'))['does']}
    assert does == {'wet': ('begin', 'humidifying'), 'dry': ('begin', 'dehumidifying')}, does
    (tmp_path / 'u').mkdir()
    (tmp_path / 'u' / 'port.llp').write_text(port.replace('ha_humidifier_humidifier', 'ha_humidifier_unclassed'))
    with pytest.raises(ValueError):
        ports.compiled(tmp_path / 'u')


def test_the_devices_cards_verbs_are_each_kinds(tmp_path):
    """The devices card over Home Assistant's kinds (s-bc9a6dee): ON is begin on the class of hers each kind is, never
    one class for all; two unrelated kinds, a lamp (lighting) and a dehumidifier (dehumidifying). Each leaf is known
    by its label, the entity's domain and its device class (ha.llp known_as). CONTROLS: a cover with no device class
    has no label (it is declined, never guessed), and a climate unit, classed by its modes, none yet."""
    card = os.path.join(os.path.dirname(HERE), 'devices', 'devices')
    b = ports.read(card)
    on = b['offers']['ON']
    assert on['deed'] == 'begin' and on['class'] is None, on
    assert ['begin', 'lighting'] in on['kinds'] and ['begin', 'dehumidifying'] in on['kinds'], on
    got = ports.compiled(card)
    known = got.split('\nH known_as\n', 1)[1].split('\nH ', 1)[0].splitlines()
    assert 'h *ha_light light' in known and 'h *ha_humidifier_dehumidifier humidifier_dehumidifier' in known, known
    labels = {r.split()[2] for r in known}
    assert 'cover' not in labels and 'humidifier' not in labels, 'an unclassed cover or humidifier has no label'
    assert not any(r.startswith('h *ha_climate') for r in known), 'climate waits for its modes'
    assert ports.check(b, card) == []


def test_the_card_reaches_a_water_heater_a_siren_and_an_alarm():
    """The devices card over slices 4 and 5's leaves (nina-controller, 2026-12-16). A water heater is on, off and set as
    a climate is (two unrelated kinds, one verb: SET is set on climate and on water_heating), and her own ideas may
    reach it. A siren is sounded and silenced, an alarm armed and disarmed: their own verbs, each a person's
    (persons), never ON or OFF, and each on its own HA kind only, never on a parent (ha_entity). The alarm's deeds
    are guarding's own, arm and disarm, which agency bars to a guest (the user, 2026-12-16). CONTROL: ON reaches no
    siren and no alarm, and no verb of the card's is a person's on a water heater's ON."""
    card = os.path.join(os.path.dirname(HERE), 'devices', 'devices')
    b = ports.read(card)
    off = b['offers']
    assert ['begin', 'water_heating'] in off['ON']['kinds'] and ['end', 'water_heating'] in off['OFF']['kinds'], off['ON']
    assert ['set', 'water_heating'] in off['SET']['kinds'] and ['set', 'climate'] in off['SET']['kinds'], off['SET']
    one = {v: (off[v]['deed'], off[v]['class']) for v in ('SOUND', 'SILENCE', 'ARM', 'DISARM')}
    assert one == {'SOUND': ('begin', 'alarming'), 'SILENCE': ('end', 'alarming'), 'ARM': ('arm', 'guarding'),
                   'DISARM': ('disarm', 'guarding')}, one
    rows = ports.rows(ports.compiled(card))
    persons = {r[0] for r in rows['persons']}
    assert {'sound', 'silence', 'arm', 'disarm'} <= persons and not {'on', 'off'} & persons, persons
    for v in ('ON', 'OFF'):
        assert not any(k[1] in ('alarming', 'guarding') for k in off[v]['kinds']), (v, off[v])
    known = ports.compiled(card).split('\nH known_as\n', 1)[1].split('\nH ', 1)[0].splitlines()
    for leaf, label in (('ha_water_heater', 'water_heater'), ('ha_siren', 'siren'),
                        ('ha_alarm_control_panel', 'alarm_control_panel')):
        assert 'h *%s %s' % (leaf, label) in known, (leaf, known)
    stands = {r[0]: r[2] for r in rows['stands_for']}
    assert stands['water_heater'] == 'water_heating' and stands['siren'] == 'alarming' and stands['alarm'] == 'guarding'
    assert ports.check(b, card) == []


def test_a_water_heater_heats_water_not_a_room(tmp_path):
    """Slice 4 of the HA alignment: HA's water heater is water_heating, a function of its own beside heating; a port's
    begin on it is water_heating's, never heating's."""
    port = ('catalog t_port 1.\ninclude "ontology/port/ha.llp".\ntype t_verb < offered {hot warm}.\n'
            'does(hot, begin, X) :- X : ha_water_heater.\ndoes(warm, begin, X) :- X : ha_climate_heat.\n')
    (tmp_path / 't').mkdir()
    (tmp_path / 't' / 'port.llp').write_text(port)
    does = {r[0]: (r[1], r[2]) for r in ports.rows(ports.compiled(tmp_path / 't'))['does']}
    assert does == {'hot': ('begin', 'water_heating'), 'warm': ('begin', 'heating')}, does


def test_disarming_and_silencing_wait_for_a_yes(tmp_path):
    """Slice 5 of the HA alignment: HA's alarm panel is guarding, an activity: arming it is mild, disarming it
    lasting (it lets people in). HA's siren is alarming, an activity too: sounding it is mild, stopping it a person's
    word (she never ends an alarm on a wish for quiet; claudia's review). CONTROL: neither is under function, whose
    end is mild."""
    import check
    port = ('catalog t_port 1.\ninclude "ontology/port/ha.llp".\ntype t_verb < offered {arm disarm sound hush}.\n'
            'does(arm, arm, X) :- X : ha_alarm_control_panel.\ndoes(disarm, disarm, X) :- X : ha_alarm_control_panel.\n'
            'does(sound, begin, X) :- X : ha_siren.\ndoes(hush, end, X) :- X : ha_siren.\n')
    (tmp_path / 't').mkdir()
    (tmp_path / 't' / 'port.llp').write_text(port)
    does = {r[0]: (r[1], r[2]) for r in ports.rows(ports.compiled(tmp_path / 't'))['does']}
    assert does['disarm'] == ('disarm', 'guarding') and does['hush'] == ('end', 'alarming'), does
    root = str(tmp_path / 'onto')
    shutil.copytree(HERE, root, ignore=shutil.ignore_patterns('testdata', '__pycache__', 'trial', 'scenarios'))
    bwd, _ = check.schema(root)
    got, _ = check.extents(root, check.ORDER, ['lastingly', 'milding', 'above'], bwd)
    lasting, mild = {tuple(r) for r in got['lastingly']}, {tuple(r) for r in got['milding']}
    for verb in ('disarm', 'hush'):
        assert does[verb] in lasting and does[verb] not in mild, (verb, does[verb])
    for verb in ('arm', 'sound'):
        assert does[verb] in mild and does[verb] not in lasting, (verb, does[verb])
    above = {tuple(r) for r in got['above']}
    assert ('guarding', 'function') not in above and ('alarming', 'function') not in above and ('end', 'function') in mild


def test_recording_waits_for_a_yes_and_a_mower_pauses_as_a_vacuum(tmp_path):
    """Slice 6 of the HA alignment: HA's camera is watching, an activity: recording (begin) is lasting, stopping it
    mild. HA's lawn mower is mowing, a procedure: it pauses and resumes at a word and waits for a yes to begin, the
    rows of procedure on two unrelated kinds (a vacuum's cleaning and a mower's mowing). CONTROL: recording is not
    mild."""
    import check
    port = ('catalog t_port 1.\ninclude "ontology/port/ha.llp".\n'
            'type t_verb < offered {record unrecord mow mow_pause mow_resume vac vac_pause}.\n'
            'does(record, begin, X) :- X : ha_camera.\ndoes(unrecord, end, X) :- X : ha_camera.\n'
            'does(mow, begin, X) :- X : ha_lawn_mower.\ndoes(mow_pause, pause, X) :- X : ha_lawn_mower.\n'
            'does(mow_resume, resume, X) :- X : ha_lawn_mower.\n'
            'does(vac, begin, X) :- X : ha_vacuum.\ndoes(vac_pause, pause, X) :- X : ha_vacuum.\n')
    (tmp_path / 't').mkdir()
    (tmp_path / 't' / 'port.llp').write_text(port)
    does = {r[0]: (r[1], r[2]) for r in ports.rows(ports.compiled(tmp_path / 't'))['does']}
    assert does['record'] == ('begin', 'watching') and does['mow'] == ('begin', 'mowing'), does
    root = str(tmp_path / 'onto')
    shutil.copytree(HERE, root, ignore=shutil.ignore_patterns('testdata', '__pycache__', 'trial', 'scenarios'))
    bwd, _ = check.schema(root)
    got, _ = check.extents(root, check.ORDER, ['lastingly', 'milding'], bwd)
    lasting, mild = {tuple(r) for r in got['lastingly']}, {tuple(r) for r in got['milding']}
    for verb in ('record', 'mow', 'vac'):
        assert does[verb] in lasting and does[verb] not in mild, (verb, does[verb])
    for verb in ('unrecord', 'mow_pause', 'mow_resume', 'vac_pause'):
        assert does[verb] in mild and does[verb] not in lasting, (verb, does[verb])


def test_another_compositions_skills_reach_a_ports_own_check(tmp_path):
    """A plugin whose adapter is its port names a skill of the car's table (providers.py --provides): the port check
    reads that table when it is given, hers when it is not (CONTROL). Through providers.py: test_providers.py."""
    import providers
    import yaml
    car = tmp_path / 'car.yaml'
    car.write_text(yaml.safe_dump({'skills': {'car_air': {'classes': ['cooling', 'heating'], 'port': 'the car'}}}))
    folder = os.path.join(ADAPTERS, 'tuya')
    b = copy.deepcopy(ports.read(folder))
    b['provides'] = {'car_air': ['cooling']}
    assert 'car_air: not one of her skills' in '; '.join(ports.check(b, folder))                      # CONTROL: hers
    assert ports.check(b, folder, providers.ontology(table=str(car))) == []                          # the car's
    assert 'cooking: not one of her skills' in '; '.join(
        ports.check(dict(b, provides={'cooking': ['cooling']}), folder, providers.ontology(table=str(car))))
