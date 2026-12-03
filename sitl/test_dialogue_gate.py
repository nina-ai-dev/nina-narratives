"""Contract parity with nina-live a26fe9c, plus the choice-port checks missing there."""
import json
from pathlib import Path

import pytest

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
    gate.turn('t', 'Yes!', 'owner', 1)
    assert gate.judge(p) == dict(outcome='clarify', reason='not heard')
    gate.delivered(card, 'owner', 'full')
    gate.turn('t2', 'Yes!', 'owner', 2)
    p['turn'] = 't2'
    assert gate.judge(p)['outcome'] == 'committed'
    gate.retire(card)
    gate.turn('t2', 'Yes!', 'owner', 3)  # retransmission retains the original floor event
    assert gate.judge(p)['outcome'] == 'duplicate'
    gate.turn('t3', 'Yes!', 'owner', 4)
    assert gate.judge(dict(p, turn='t3'))['reason'] == 'stale'
    assert submitted == [p]


def test_quotes_roles_and_current_world():
    calls = []
    gate = DialogueGate('s', {'host': 'owner'}, current=lambda c: False,
                        submit=lambda t, p: calls.append(p))
    p = dict(turn='u1', kind='request', tool='tell_home', args={'text': 'look up the timetable'},
             evidence='look up the timetable', also=[])
    gate.turn('u1', 'Please look up the timetable.', 'unknown', 0)
    assert gate.judge(p)['reason'] == 'who is answering'
    gate.turn('u2', 'Please look up the timetable.', 'host', 1)
    p['turn'] = 'u2'
    assert gate.judge(dict(p, evidence=''))['reason'] == 'no evidence'
    assert gate.judge(dict(p, evidence='change my mood')) == dict(outcome='rejected', reason='not what was said')
    assert gate.judge(p)['outcome'] == 'committed'
    assert gate.judge(p)['outcome'] == 'duplicate'
    assert len(calls) == 1
    assert said("Turn on those kitchen lights", "turn on the kitchen lights")
    card = dict(id='c', generation='g', addressees=['host'], options=[dict(id='yes')])
    gate.publish(card)
    gate.delivered(card, 'host', 'full')
    gate.turn('u3', 'yes', 'host', 2)
    assert gate.judge(dict(turn='u3', kind='answer', evidence='yes', card='c', generation='g',
                           option='yes'))['reason'] == 'stale'


@pytest.mark.parametrize('scene', ['dialogue-wrong-step', 'dialogue-unasked', 'dialogue-guest'])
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
    elif scene == 'dialogue-unasked':
        assert verdicts == ['committed', 'clarify'] and last['verdict']['reason'].startswith('the same words')
        assert len([r for r in rows if r.get('async_answer') and r['accepted']]) == 1
        assert any(r.get('hers') == 'propose' and r.get('class') == 'airing' for r in rows)
        assert not any(u.get('member') == 'temperament' for u in result['utterances'])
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
