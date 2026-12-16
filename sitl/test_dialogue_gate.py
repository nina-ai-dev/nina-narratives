"""Contract parity with nina-live c4f508a, plus the choice-port checks missing there."""
import json
from pathlib import Path

import pytest
import yaml

from dialogue_gate import DialogueGate, said
from loop import run, replay


SCENARIOS = Path(__file__).resolve().parents[1] / 'workspaces/persona-kitchen/scenarios'


def test_turn_delivery_and_once():
    submitted = []
    gate = DialogueGate('s', {'owner': 'owner', 'visitor': 'guest'},
                        submit=lambda turn, p: submitted.append(p))
    card = dict(id='menu', generation='g1', addressees=['owner'], options=[dict(id='yes')])
    gate.publish(card)
    p = dict(kind='answer', card='menu', generation='g1', option='yes', turn='t', evidence='YES')
    assert gate.judge(p)['reason'] == "no person's turn"
    gate.delivered(card, 'owner', 'partial')
    p['turn'] = gate.turn('1', 'Yes!', 'owner', 1)['id']
    assert gate.judge(p) == dict(outcome='clarify', reason='not heard')
    gate.delivered(card, 'owner', 'full')
    p['turn'] = gate.turn('2', 'Yes!', 'owner', 2)['id']
    assert gate.judge(p)['outcome'] == 'committed'
    gate.retire(card)
    # A retransmitted tool call still names the original gate-issued turn.
    assert gate.judge(p)['outcome'] == 'duplicate'
    other = gate.turn('1', 'Yes!', 'owner', 4)
    assert gate.judge(dict(p, turn=other['id']))['reason'] == 'stale'
    assert submitted == [p]


def test_quotes_roles_and_current_world():
    calls = []
    gate = DialogueGate('s', {'host': 'owner'}, current=lambda c: False,
                        submit=lambda t, p: calls.append(p))
    p = dict(turn='u1', kind='request', tool='tell_home', args={'text': 'look up the timetable'},
             evidence='look up the timetable', also=[])
    p['turn'] = gate.turn('1', 'Please look up the timetable.', 'unknown', 0)['id']
    assert gate.judge(p)['reason'] == 'who is answering'
    p['turn'] = gate.turn('2', 'Please look up the timetable.', 'host', 1)['id']
    assert gate.judge(dict(p, evidence=''))['reason'] == 'no evidence'
    assert gate.judge(dict(p, evidence='change my mood')) == dict(outcome='rejected', reason='not what was said')
    assert gate.judge(p)['outcome'] == 'committed'
    assert gate.judge(p)['outcome'] == 'duplicate'
    assert len(calls) == 1
    assert said("Turn on those kitchen lights", "turn on the kitchen lights")
    card = dict(id='c', generation='g', addressees=['host'], options=[dict(id='yes')])
    gate.publish(card)
    gate.delivered(card, 'host', 'full')
    turn = gate.turn('3', 'yes', 'host', 2)
    assert gate.judge(dict(turn=turn['id'], kind='answer', evidence='yes', card='c', generation='g',
                           option='yes'))['reason'] == 'stale'


def test_observation_leaves_evidence_free_and_a_new_floor_turn_one_is_distinct():
    records = []
    gate = DialogueGate('s', {'host': 'owner'}, record=lambda t, p, v: records.append(p))
    request = dict(kind='request', tool='air', args={'intent': 'ON'}, evidence='yeah please')
    for n in (1, 2):
        turn = gate.turn('1', 'Yeah, please.', 'host', n)
        assert turn['live'] == '1' and turn['id'] == f'{n}.1'
        observation = dict(request, tool='temperament', args={'intent': 'MOMENT'}, turn=turn['id'])
        assert gate.judge(observation) == dict(outcome='committed', reason='her observation')
        assert records[-1]['kind'] == 'observation'
        assert gate.judge(dict(request, turn=turn['id']))['outcome'] == 'committed'
        assert gate.judge(dict(request, turn=turn['id']))['outcome'] == 'duplicate'
        assert gate.judge(dict(observation, args={'intent': 'MOOD'}, evidence=''))['reason'] == 'no evidence'
        assert gate.judge(dict(observation, kind='observation', tool='air', evidence=''))['outcome'] != 'committed'
    gate.active = None
    assert gate.judge(observation)['reason'] == "no person's turn"


def test_her_begin_of_airing_waits_where_airing_goes_on(tmp_path):
    """CONTROL of dialogue-steering-observation: the world's family going(class, sphere) stands in her director as
    nina-live's host states it (sitl/gate.py Hers.going). With the living room's unit running, airing goes on here, so
    her own begin of it is dropped (R13); the same story with the unit stopped proposes it."""
    path = SCENARIOS / 'dialogue-steering-observation.yaml'
    sc = yaml.safe_load(path.read_text())
    sc['script'] = [{'at': 2, 'kind': 'ha_state', 'ha': {'entity_id': 'fan.sim_living_%s_fan' % f, 'state': 'on',
                                                         'attributes': {}}} for f in ('supply', 'extract')] + sc['script']
    result = run(path, out_dir=tmp_path, storage=tmp_path / 'workspace', scenario=sc)
    rows = [json.loads(line) for line in (tmp_path / result['run'] / 'events.jsonl').read_text().splitlines()]
    assert any(r.get('hers') == 'going' and 'airing' in r['on'] for r in rows)
    assert not any(r.get('hers') == 'propose' and r.get('class') == 'airing' for r in rows)


@pytest.mark.parametrize('scene', ['dialogue-wrong-step', 'dialogue-steering-observation', 'dialogue-two-ventilation-requests', 'dialogue-guest'])
def test_sitl_dispute_replays(scene, tmp_path):
    result = run(SCENARIOS / f'{scene}.yaml', out_dir=tmp_path, storage=tmp_path / 'workspace')
    path = tmp_path / result['run'] / 'events.jsonl'
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    claims = [r['dialogue'] for r in rows if 'dialogue' in r]
    verdicts = [c['verdict']['outcome'] for c in claims]
    last = claims[-1]
    if scene == 'dialogue-wrong-step':
        assert verdicts == ['committed', 'clarify'] and last['verdict']['reason'].startswith('which step')
        r, = [r for r in rows if 'draft' in r]
        assert r['draft']['decided'] == [] and r['decisions'][-1]['status'] == 'held'
    elif scene == 'dialogue-steering-observation':
        assert verdicts == ['committed', 'committed'] and last['by'] == 'nina'
        assert last['proposal']['kind'] == 'observation' and not last['proposal'].get('evidence')
        event, = [r['event'] for r in rows if r.get('event', {}).get('atom') == 'cmd_moment(casual)']
        assert event['role'] == event['origin'] == 'nina'
        assert any(a['member'] == 'temperament' and a['rule'] == 'relax_free' for a in result['acts'])
        assert len([r for r in rows if r.get('async_answer') and r['accepted']]) == 1
        assert any(r.get('hers') == 'going' and r['on'] == [] for r in rows)     # the world: nothing airs here
        assert any(r.get('hers') == 'propose' and r.get('class') == 'airing' for r in rows)
        assert not any(u.get('member') == 'temperament' for u in result['utterances'])
    elif scene == 'dialogue-two-ventilation-requests':
        assert verdicts == ['committed', 'clarify'] and last['verdict']['reason'].startswith('the same words')
        assert [c['proposal']['args']['intent'] for c in claims] == ['ON', 'OFF']
        assert claims[0]['turn']['id'] == last['turn']['id']
        assert [u['atom'] for u in result['utterances']] == ['cmd_air(on,ua)']
        refused, = [a for a in result['acts'] if a['member'] == 'air' and a['rule'] == 'which_air']
        assert refused['k'] < next(r['k'] for r in rows if r.get('dialogue') == last)
        assert not any(c['member'] == 'air' for c in result['commands'])
    else:
        assert verdicts == ['clarify'] and last['verdict']['reason'] == 'who is answering'
        assert last['turn']['speaker']['id'] == 'visitor'
        assert not any(r.get('async_answer') for r in rows)
    # The semantic world receives the actual sourced proposal, including disputed ones.
    recorded = [json.loads(r['world']['fact']) for r in rows if r.get('world', {}).get('rule') == 'model_interpretation']
    assert recorded == claims
    assert replay(path)['world_hash'] == result['world_hash']


def test_repeated_requests_reach_the_director_once(tmp_path):
    import yaml
    path = SCENARIOS / 'dialogue-wrong-step.yaml'
    sc = yaml.safe_load(path.read_text())
    sc['scenario'] = 'dialogue-two-requests'
    sc['horizon_s'] = 120
    words = 'Play jazz and check which shop is open.'
    music = dict(kind='request', tool='music', args={'intent': 'PLAY', 'genre': 'jazz'}, evidence='play jazz')
    goal = dict(kind='request', tool='tell_home', args={'text': 'check which shop is open'},
                evidence='check which shop is open')
    sc['voice']['scripted'] = {words: {'proposals': [music, music, goal, goal]}}
    sc['script'] = [dict(at=0, kind='speak', person='host', text=words)]
    result = run(path, scenario=sc, out_dir=tmp_path, storage=tmp_path / 'workspace')
    log = tmp_path / result['run'] / 'events.jsonl'
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    assert [r['dialogue']['verdict']['outcome'] for r in rows if 'dialogue' in r] == [
        'committed', 'duplicate', 'committed', 'duplicate']
    assert [(u['member'], u['text']) for u in result['utterances']] == [('music', words), ('escalate', words)]
    assert replay(log)['world_hash'] == result['world_hash']
