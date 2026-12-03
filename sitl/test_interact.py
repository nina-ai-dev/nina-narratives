"""The interactive port keeps a reply tied to the menu that was shown."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from interact import Port


AIRING = 'choose_remedy[E=begin,K=airing]'
COOLING = 'choose_remedy[E=begin,K=cooling]'


class Session:
    def __init__(self):
        self.events_tbl = [('clause', 'price_remedies', SimpleNamespace(name=name))
                           for name in (AIRING, COOLING, 'drop_option')]
        self.stage = 'price_remedies'
        self.counts = {'going(cooking)': 1}
        self.enabled = [(0, 1.0), (1, 1.0), (2, 1.0)]
        self.fired = []

    def _candidates(self):
        return self.enabled

    def _sample(self):
        ws = self._candidates()
        return self._fire(ws[0][0], 'sampled', ws) if ws else None

    def _fire(self, i, how, ws):
        self.fired.append((i, how))
        return self.events_tbl[i][2].name


def test_holds_choices_then_fires_the_reply():
    repl = Session()
    port = Port('director', repl, ['price_remedies'], show=['going'])
    assert repl._sample() is None
    assert [name for name, _ in port.menu['options']] == [AIRING, COOLING]
    port.answer_with(COOLING)
    assert repl.fired == []
    assert repl._sample() == COOLING
    assert repl.fired == [(1, 'interactive')]


def test_an_option_with_a_changed_context_needs_a_new_reply():
    repl = Session()
    port = Port('director', repl, ['price_remedies'], show=['going'])
    assert repl._candidates() == []
    port.answer_with(AIRING)
    repl.counts = {'going(gathering)': 1}

    assert repl._sample() is None
    assert not repl.fired
    assert port.menu['state'] == ['going(gathering)']
    assert port.history[0]['stale'] == AIRING
    assert port.answer is None


def test_stale_reply_does_not_choose_an_alternative_or_carry_over():
    repl = Session()
    port = Port('director', repl, ['price_remedies'])
    assert repl._candidates() == []
    port.answer_with(AIRING)
    repl.enabled = [(1, 1.0), (2, 1.0)]

    assert repl._sample() is None
    assert port.menu['options'] == [(COOLING, 1.0)]
    port.answer_with(COOLING)
    repl.enabled = [(2, 1.0)]

    assert repl._sample() == 'drop_option'
    assert port.menu is None and port.answer is None
    repl.enabled = [(1, 1.0)]
    assert repl._sample() is None
    assert repl.fired == [(2, 'sampled')]


def test_choice_port_binds_only_where_a_person_can_be_reached(tmp_path):
    import interact as I
    (tmp_path / 'director').mkdir()
    (tmp_path / 'director' / 'choices.yaml').write_text(
        'port: choice\nstages:\n  price_remedies: {rules: [choose_remedy], when_isolated: sample}\n')
    decls = {'director': I.declared(tmp_path, 'director')}
    assert decls['director'] == {'price_remedies': {'rules': ['choose_remedy'], 'when_isolated': 'sample', 'mode': 'hold'}}
    attach = lambda member, stages, rules, mode: (member, tuple(stages), tuple(rules), mode)
    ports, recs = I.bind('interactive', decls, attach)
    assert ports == {'director': ('director', ('price_remedies',), ('choose_remedy',), 'hold')}
    assert recs[0]['choice_port'] == 'bound'
    ports, recs = I.bind('isolated', decls, attach)
    assert ports == {} and recs[0]['choice_port'] == 'unbound' and recs[0]['fallback'] == 'sample'


def test_an_isolated_runtime_refuses_a_choice_that_needs_a_person(tmp_path):
    import pytest
    import interact as I
    decls = {'director': {'price_remedies': {'rules': ['choose_remedy'], 'when_isolated': 'refuse', 'mode': 'async'}}}
    with pytest.raises(ValueError, match='cannot reach'):
        I.bind('isolated', decls, lambda *a: None)
    ports, recs = I.bind('interactive', decls, lambda *a: a[-1])
    assert ports == {'director': 'async'} and recs[0]['mode'] == 'async'
