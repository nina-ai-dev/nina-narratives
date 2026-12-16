"""Remedy's reading alone (nina-controller, 2026-12-16): her own notice of a reading nothing known explains is answered
by what the place has that pushes it back, as advice. CONTROL: the rule taken out, the same traces advise nothing and
leave the why. A person's why is not hers to advise on: it stays a question. CONTROL: the notice's gate taken out, it
is advised."""
import os
import shutil
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pysim  # noqa: E402

TRACES = ['20-warm-nothing-known-airing-there-advised', '22-cold-nothing-known-heating-there-advised',
          '28-stale-nothing-known-airing-there-advised']
RULE = ('qui alone_start [dyn] : act * uncaused(Q, L) * noticed(Q, L) * $why(Q, L) * opposer_first(K) '
        '-o act * alone_at(Q, L, K) @first.\n')
# Only her own notice is advised on (nina-controller, 2026-12-16): a person's why stays their question, on two unrelated
# qualities and functions (freshness and airing, temperature and cooling).
THEIRS = ['30-stale-asked-why-airing-there-their-question', '31-warm-asked-why-cooling-there-their-question']
GATE = ' * noticed(Q, L)'


def states(root, name):
    world = os.path.join(root, 'sim', 'world.llp')
    out = []
    for seed in pysim.SEEDS:
        st, err = pysim.final_state(world, os.path.join(HERE, 'sim', name + '.repl'), seed)
        assert st is not None, err
        out.append(st)
    return out


@pytest.mark.parametrize('name', TRACES)
def test_a_reading_alone_is_advised(name):
    for st in states(HERE, name):
        assert any(a.startswith('suggest(begin,') for a in st), st
        assert not any(a.startswith('propose(') for a in st), st
        assert any(a.startswith('why(') for a in st), st  # offered beside her question, not in its place


@pytest.mark.parametrize('name', TRACES)
def test_control_without_the_rule_the_advice_is_gone(tmp_path, name):
    root = tmp_path / 'ontology'
    shutil.copytree(HERE, root, ignore=shutil.ignore_patterns('__pycache__', '*.out'))
    remedy = root / 'behavior' / 'remedy' / 'remedy.llp'
    s = remedy.read_text()
    assert RULE in s
    remedy.write_text(s.replace(RULE, '', 1))
    for st in states(str(root), name):
        assert not any(a.startswith(('suggest(', 'propose(')) for a in st), st
        assert any(a.startswith('why(') for a in st), st


def ontology_copy(tmp_path, old, new):
    root = tmp_path / 'ontology'
    shutil.copytree(HERE, root, ignore=shutil.ignore_patterns('__pycache__', '*.out'))
    remedy = root / 'behavior' / 'remedy' / 'remedy.llp'
    s = remedy.read_text()
    assert old in s
    remedy.write_text(s.replace(old, new, 1))
    return str(root)


@pytest.mark.parametrize('name', THEIRS)
def test_a_persons_why_is_not_advised(name):
    for st in states(HERE, name):
        assert not any(a.startswith(('suggest(', 'propose(')) for a in st), st
        assert any(a.startswith('why(') for a in st), st


@pytest.mark.parametrize('name', THEIRS)
def test_control_without_the_notice_a_persons_why_is_advised(tmp_path, name):
    root = ontology_copy(tmp_path, RULE, RULE.replace(GATE, '', 1))
    for st in states(root, name):
        assert any(a.startswith('suggest(begin,') for a in st), st
