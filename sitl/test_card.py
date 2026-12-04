"""A voiced card preserves the meaning of its options."""
import io
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card


MENU = {
    'state': ['going(cooking)'],
    'options': [('choose_remedy[E=begin,K=airing]', 1.0), ('choose_remedy[E=begin,K=cooling]', 1.0)],
}


def answer_with(monkeypatch, response):
    envelope = {'message': {'content': json.dumps(response)}}
    monkeypatch.setattr(card.urllib.request, 'urlopen',
                        lambda *args, **kwargs: io.StringIO(json.dumps(envelope)))


def test_voiced_card_uses_the_question_and_keeps_canonical_labels(monkeypatch):
    labels_swapped = [
        {'id': MENU['options'][0][0], 'words': 'begin the cooling'},
        {'id': MENU['options'][1][0], 'words': 'begin the airing'},
    ]
    answer_with(monkeypatch, {'question': 'Which would you prefer?', 'options': labels_swapped})
    result = card.reworded(MENU, 'voice-test')
    assert result['question'] == 'Which would you prefer?'
    assert result['options'] == card.plain(MENU)['options']


def test_malformed_voiced_question_uses_plain_card(monkeypatch):
    answer_with(monkeypatch, ['Which would you prefer?'])
    result = card.reworded(MENU, 'voice-test')
    assert result['refused'] == 'the model did not return a question'
    assert {k: v for k, v in result.items() if k != 'refused'} == card.plain(MENU)
