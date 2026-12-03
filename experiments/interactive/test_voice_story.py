"""A spoken card leaves the planning state alone until a valid answer."""
import contextlib
import io
from pathlib import Path
import sys
from types import SimpleNamespace

from metis.lang.repl import Repl

import story

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'sitl'))
import voice_loop


def test_unanswered_card_stays_held(monkeypatch):
    monkeypatch.chdir(story.HERE)
    with contextlib.redirect_stdout(io.StringIO()):
        session = Repl('plan_together.llp', seed=1, plugin='../../ontology/weights.py:make', terminal=True)

    def no_answer(card):
        assert card['context'][0] == 'Current menu: undecided'
        assert 'Agreed: none' in card['context']
        assert any(line.startswith('Still open:') for line in card['context'])
        return None, [{'nina': 'Shall we simplify?'}, {'host': 'I am still thinking.'}], []

    _, choices, state, plan = story.tell_plan(session, None, SimpleNamespace(steps=3000), no_answer)
    assert choices[0]['status'] == 'held' and choices[0]['rule'] is None
    assert choices[0]['voice'][-1]['host'] == 'I am still thinking.'
    assert session.stage == 'plan_choice' and state['plan_turn'] == 1
    assert all(not atom.startswith(('planned(', 'chosen_step(', 'confirm_step(')) for atom in state)
    assert plan['decided'] == []


def test_choice_before_the_person_speaks_is_held():
    voice = SimpleNamespace(home=lambda _: None, card=lambda _: {'chosen': 'first', 'say': 'I have decided.'})
    chosen, transcript, _ = voice_loop.converse(voice, None, {}, [])
    assert chosen is None
    assert transcript[0]['chosen'] == 'first' and transcript[0]['premature_choice']


def test_turn_limit_passes_public_card_context_and_keeps_answer_open():
    card = {'context': ['Current menu: simple', 'Agreed: main dish'],
            'question': 'Shall we keep it?', 'options': [{'id': 'internal-yes', 'words': 'Keep it'}]}
    heard = []

    def reply(said, context, card):
        assert card and context == ['Current menu: simple', 'Agreed: main dish']
        heard.append(said)
        return 'I am still deciding.', 10

    voice = SimpleNamespace(home=lambda _: None, card=lambda _: {'say': 'Shall we keep it?'},
                            hear=lambda _: {'say': 'What would you prefer?'})
    person = SimpleNamespace(name='host', reply=reply)
    chosen, talk, _ = voice_loop.converse(voice, person, card, [], turns=2, share_context=True)
    assert chosen is None and len(heard) == 2 and len(talk) == 5
