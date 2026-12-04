"""A delivered steer still needs an audible question."""
import json
from pathlib import Path

import yaml

from loop import replay, run
from voice_loop import Voice


def test_a_failed_steered_reply_asks_the_card_separately(monkeypatch, tmp_path):
    path = (Path(__file__).resolve().parents[1] /
            'workspaces/persona-kitchen/scenarios/hot-kitchen-steer.yaml')
    scenario = yaml.safe_load(path.read_text())
    scenario['voice']['scripted'] = {}
    scenario['truth']['people']['host']['lines'] = ['Open a window.']
    scripted = Voice._trial_reply

    def reply(voice, request):
        if request['op'] == 'steer':
            return {'steered': True}, []
        if request['op'] == 'wait':
            return {'landed': 1, 'say': '', 'error': '402: in_flight_budget_exhausted'}, []
        if request['op'] == 'hear':
            return {'say': 'I heard you.'}, [dict(turn=request['turn'], kind='answer',
                card=voice.open['id'], generation=voice.open['generation'],
                option=voice.open['options'][0]['id'], evidence=request['text'])]
        return scripted(voice, request)

    monkeypatch.setattr(Voice, '_trial_reply', reply)
    result = run(path, scenario=scenario, storage=tmp_path / 'workspace', out_dir=tmp_path)
    log = tmp_path / result['run'] / 'events.jsonl'
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    turn, = [r for r in rows if 'run_end' in r]
    assert turn['landed'] == 1 and turn['error'].startswith('402:')
    assert turn['card_after'] == 'the steered run produced no usable speech'
    selection, = [r for r in rows if 'async_answer' in r]
    assert selection['accepted'] and selection['k'] == turn['k'] + 1
    assert replay(log)['world_hash'] == result['world_hash']
