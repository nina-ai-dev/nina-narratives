"""A delayed reply consumes only the offers on the card's reading."""
from collections import Counter
import io
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from interact import AsyncPort


class Live:
    def __init__(self, counts):
        self.repl = SimpleNamespace(counts=Counter(counts), _candidates=lambda: [])
        self.agents = SimpleNamespace(agents={'director': SimpleNamespace(repl=self.repl)})

    def take(self, member, lines, by):
        assert member == 'director' and by == 'world'
        for line in lines:
            atom, count = line[1:].rsplit(' ', 1)
            self.repl.counts[atom] += int(count) * (1 if line[0] == '+' else -1)
            assert self.repl.counts[atom] >= 0
        return True


AIRING_HOT = 'offered(begin,airing,temperature,high)'
COOLING_HOT = 'offered(begin,cooling,temperature,high)'
AIRING_STALE = 'offered(begin,airing,freshness,low)'


def test_identical_deed_has_one_offer_per_reading():
    live = Live([AIRING_HOT, COOLING_HOT, COOLING_HOT, AIRING_STALE])
    port = AsyncPort('director', live, ['price_remedies'])
    port.new_cards()
    stale, hot = port.cards.values()
    assert stale['cause'] == ('freshness', 'low') and hot['cause'] == ('temperature', 'high')
    assert stale['options'] == [('begin', 'airing')]
    assert hot['options'] == [('begin', 'airing'), ('begin', 'cooling')]

    assert port.choose(hot['id'], ('begin', 'airing'), {'temperature': 'high', 'freshness': 'low'})
    assert live.repl.counts['chosen(begin,airing,temperature,high)'] == 1
    assert live.repl.counts[AIRING_STALE] == 1 and live.repl.counts[COOLING_HOT] == 0
    assert set(port.cards) == {stale['id']}
    assert not port.choose(hot['id'], ('begin', 'airing'), {'temperature': 'high'})
    port.clear_unused_answers()
    assert live.repl.counts['chosen(begin,airing,temperature,high)'] == 0


def test_reply_on_new_reading_or_withdrawn_card_cannot_select_a_reoffer():
    live = Live([AIRING_HOT, AIRING_STALE])
    port = AsyncPort('director', live, ['price_remedies'])
    port.new_cards()
    stale, hot = port.cards.values()
    assert not port.choose(hot['id'], ('begin', 'airing'), {})
    assert not port.choose(hot['id'], ('begin', 'airing'), {'temperature': 'fair'})

    live.repl.counts[AIRING_HOT] = 0
    live.repl.counts['withdrawn(temperature,high)'] = 2
    assert port.withdrawn() == [(hot['id'], ('temperature', 'high'), [])]
    assert set(port.cards) == {stale['id']}
    assert live.repl.counts['withdrawn(temperature,high)'] == 0

    live.repl.counts[AIRING_HOT] = 1
    port.new_cards()
    new, = [c for c in port.cards.values() if c['cause'] == ('temperature', 'high')]
    assert new['id'] != hot['id']
    assert not port.choose(hot['id'], ('begin', 'airing'), {'temperature': 'high'})
    assert port.choose(new['id'], ('begin', 'airing'), {'temperature': 'high'})


def test_end_receipt_retires_card_before_its_rules_run():
    live = Live([AIRING_HOT, AIRING_STALE, 'offer_support(begin,airing,temperature,high,cooking)'])
    port = AsyncPort('director', live, ['price_remedies'])
    port.new_cards()
    _, hot = port.cards.values()
    port.notice_ends({'cooking'})
    assert not port.choose(hot['id'], ('begin', 'airing'), {'temperature': 'high'})

    live.repl.counts[AIRING_HOT] = 0
    live.repl.counts['withdrawn_end(temperature,high,cooking)'] = 1
    assert port.withdrawn() == [(hot['id'], ('temperature', 'high'), ['cooking'])]
    assert live.repl.counts[AIRING_STALE] == 1
    port.clear_unused_answers()
    assert live.repl.counts['offer_ended(cooking)'] == 0


def test_end_receipt_withdraws_only_the_ended_occurrences_support():
    from metis.lang.repl import Repl

    root = Path(__file__).resolve().parents[1]
    director = root / 'workspaces/persona-kitchen/domains-async/director/director.llp'
    program = Repl(director, terminal=True, plugin=str(root / 'ontology/weights.py') + ':make',
                   stdout=io.StringIO())
    for atom in (
        'going(cooking)', 'noted(end,cooking)', 'offer_ended(cooking)',
        'offer_support(begin,airing,temperature,high,cooking)',
        'offer_support(begin,cooling,temperature,high,cooking)',
        'offer_support(begin,cooling,temperature,high,heating)',
        AIRING_HOT, COOLING_HOT, COOLING_HOT,
        'chosen(begin,airing,temperature,high)',
    ):
        program.onecmd('assert ' + atom)
    program.onecmd('run 40')
    assert not program.counts.get('going(cooking)')
    assert not program.counts.get(AIRING_HOT)
    assert not program.counts.get('propose(begin,airing)')
    assert program.counts[COOLING_HOT] == 1
    assert program.counts['offer_support(begin,cooling,temperature,high,heating)'] == 1
    assert program.counts['withdrawn_end(temperature,high,cooking)'] == 2
