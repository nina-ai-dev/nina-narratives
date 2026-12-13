"""sitl/narration_cases.py: every conclusion her host's templates used to say is said by its rule's own sentence.

CONTROLS, each must fail the check: a qui rule's sentence lost (as metisc gave its events none); a slot left unbound;
a class name kept with its underscores."""
import io
import re

import narration_cases as nc


def run(which='all'):
    return nc.check(which, out=io.StringIO())


def test_every_templated_conclusion_is_said_by_its_rule():
    faults, unmet = run()
    assert faults == []
    assert unmet == []


def test_control_a_qui_rules_sentence_lost(monkeypatch):
    real = nc.docs
    qui = set()
    for f in nc.ONT.rglob('*.llp'):
        qui |= set(re.findall(r'^\s*qui\s+(\w+)', f.read_text(), re.M))
    monkeypatch.setattr(nc, 'docs', lambda root=nc.ONT: {k: v for k, v in real(root).items() if k not in qui})
    faults, _ = run()
    assert any('stuck leaves given_up, and has no sentence' in f for f in faults), faults[:5]


def test_control_a_slot_left_unbound(monkeypatch):
    monkeypatch.setattr(nc, 'bind', lambda doc, name: doc)
    faults, _ = run('composed')
    assert any('a slot unbound' in f for f in faults), faults[:5]


def test_control_a_name_with_its_underscores(monkeypatch):
    monkeypatch.setattr(nc, 'bind', lambda doc, name: nc.SLOT.sub(
        lambda m: nc.bindings(name).get(m.group(1), m.group(0)), doc))
    faults, _ = run()
    assert any('underscores' in f for f in faults), faults[:5]
