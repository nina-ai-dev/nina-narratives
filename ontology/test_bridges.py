"""Each thing a bridge can get wrong is found (the good bridge is the control), and no domain is told twice."""
import copy
import glob
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units  # noqa: E402  (where a unit is: ontology/units.py)

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bridges  # noqa: E402
import check as C  # noqa: E402

LIGHTS = os.path.join(HERE, 'testdata', 'lights', 'lights')   # the retired lights, frozen (testdata/lights/README.md)


@pytest.fixture(scope='module')
def tables():
    bwd, pred = C.schema(HERE)
    got, _ = C.extents(HERE, C.ORDER, ['applying', 'milding', 'lastingly', 'binds', 'hints'], bwd)
    src = '\n'.join(open(p).read() for d in C.ORDER for p in sorted(glob.glob(units.path(HERE, d, '*.llp'))))
    speaks = ' '.join(re.search(r'catalog (\w+) (\d+)\.', open(os.path.join(HERE, 'ontology.llp')).read()).groups())
    return got, bridges.names(src, 'class'), set(pred), bridges.names(src, 'quality'), bridges.names(src, 'sphere'), speaks


def wrong(tables, edit=lambda b: None):
    b = copy.deepcopy(bridges.words(os.path.join(LIGHTS, 'bridge.yaml')))
    edit(b)
    return bridges.check('lights', b, LIGHTS, *tables)


def test_the_lights_bridge_is_right(tables):
    assert wrong(tables) == []
    assert 'presence' in tables[3] and 'here' in tables[4] and 'lighting' in tables[1]


@pytest.mark.parametrize('edit, says', [
    (lambda b: b.update(ontology='nina_ontology 1'), 'it speaks'),
    (lambda b: b.update(domain='glow'), 'it says it is'),
    (lambda b: b['concepts']['lamp'].update({'class': 'chandelier'}), 'concept lamp'),
    (lambda b: b['concepts']['lamp'].update(match='related'), 'no concept of it is lighting'),
    (lambda b: b['offers']['ON'].update(deed='remove'), 'does not apply'),
    (lambda b: b['offers']['OFF'].update(deed='begin'), 'no where tells them apart'),
    (lambda b: b['offers'].pop('OFF'), 'its verbs are'),
    (lambda b: b.update(kind='readss', offers={}), 'reads or replays'),
    (lambda b: b.update(kind='reads'), 'reads or replays'),
    (lambda b: b['offers'].update(DIM={'deed': 'lower', 'class': 'lighting'}), 'its verbs are'),
    (lambda b: b.update(own={'ON': {'effects': 'state'}}), 'its verbs are'),
    (lambda b: b.update(own={'OFF': {'effects': 'device'}}, offers={'ON': b['offers']['ON']}), 'effects: state'),
    (lambda b: b['observes'].update(illuminance={'quality': 'light', 'sphere': 'here'}), 'does not read that port'),
    (lambda b: b['observes']['present'].update(quality='mode'), 'no quality'),
    (lambda b: b['observes']['present'].update(sphere='upstairs'), 'no quality and sphere'),
    (lambda b: b['observes']['present'].pop('level'), 'what a true reading means'),
    (lambda b: b['observes']['present'].update(level='cold'), 'what a true reading means'),
    (lambda b: b.update(reports={'x': {'edges': ['switched(l1)']}}), 'no atom of hers'),
    (lambda b: b['offers']['ON'].update(takes={'device': 'lamp'}), 'from a shared name'),
    (lambda b: b['offers']['ON'].update(takes={'colour_of_it': 'what'}), 'from a shared name'),
])
def test_each_mistake_is_found(tables, edit, says):
    assert any(says in w for w in wrong(tables, edit)), wrong(tables, edit)


def test_takes_from_a_shared_name_is_right(tables):
    assert wrong(tables, lambda b: b['offers']['ON'].update(takes={'device': 'what'})) == []


def test_her_default_and_what_is_not_hers():
    ok = {'where': {'speed': 'night'}}

    def why(**offers):
        b = {'domain': 'x', 'offers': {v: {'deed': 'set', 'class': 'airing', **o} for v, o in offers.items()}}
        got = {k: set() for k in ('binds', 'hints', 'milding', 'lastingly', 'applying')}
        return '; '.join(bridges.check('x', b, LIGHTS, got, set(), set(), set(), set(), None))
    says, never = 'a default has no where', 'could never mean it'
    assert says not in why(A={'default': 'true'}, B=ok) and never not in why(A={'default': 'true'}, B=ok)   # the control
    assert says in why(A={'default': 'true', **ok}, B={})
    assert says in why(A={'default': 'true'}, B={'default': 'true'})
    assert says in why(A={'default': 'true', 'hers': 'false'})
    assert never in why(A={}, B=ok)
    assert never not in why(A={}) and never not in why(A={'hers': 'false'}, B={})
    assert 'is true or false' in why(A={'hers': 'no'})


def test_a_devices_own_state_is_no_measure_even_where_it_is_read(tables, monkeypatch):
    real = bridges.words

    def reads_light_on(path):
        d = real(path)
        if str(path).endswith('domain.yaml'):
            d['beliefs']['lit_b'] = {'port': 'light_on'}
        return d
    monkeypatch.setattr(bridges, 'words', reads_light_on)
    got = wrong(tables, lambda b: b['observes'].update(light_on={'quality': 'light', 'sphere': 'here', 'level': 'high'}))
    assert got == ["observes light_on: a device's own state is no measure of a quality"]


def test_a_domain_told_twice_is_an_error(tmp_path):
    f = tmp_path / 'skills.yaml'
    f.write_text('devices:\n  ON: [begin, function]\n')
    with pytest.raises(ValueError, match='devices has a bridge.yaml and an entry'):
        bridges.skills(file=f)
    assert bridges.skills()['devices']['ON'] == ['begin', 'lighting'] and bridges.skills()['devices']['OPEN'] == ['open', 'door']
