"""A lasting deed is held and weighed, and goes ahead unless a rule can doubt it. Where none can, the hold stops
nothing. These are all of them, from the ontology's own ground rules, so that none is added or gone unseen.

VACUOUS is a KNOWN GAP, not what is wanted (found 2026-12-01, not decided). When a rule can doubt one of them, or a
person's yes is always needed, take it off. Never put one on to make this pass: say why, and ask."""
import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
METISC = os.environ.get('METISC') or str(HERE / '../../perotheia-packages/metis-lang/src/metisc')
VACUOUS = {('begin', 'cooking'), ('begin', 'procedure'), ('end', 'cleaning'), ('end', 'cooking'), ('end', 'procedure'),
           ('end', 'washing'), ('open', 'door'), ('open', 'lock'), ('remove', 'appointment'), ('remove', 'cleaner'),
           ('remove', 'entry'), ('remove', 'food'), ('remove', 'plan'), ('remove', 'record'), ('remove', 'supply')}


def test_every_hold_that_nothing_can_doubt_is_known():
    out = subprocess.run([METISC, '--wire', str(HERE / 'sim/world.llp')], capture_output=True, text=True,
                         env=dict(os.environ, METIS_CATALOG=str(HERE / 'sim'))).stdout
    lasting, doubted = set(), set()
    for line in out.splitlines():
        if not line.startswith('E '):
            continue
        head, *parts = line.split(' ; ')
        if head.split()[-1].startswith('admit_lasting['):
            b = dict(re.findall(r'(\w+)=(\w+)', head.split()[-1]))
            lasting.add((b['D'], b['K']))
        weighed = re.search(r'weigh\((\w+),(\w+)\)', ' '.join(p for p in parts if p.startswith('c ')))
        if weighed and re.search(r'doubt\(', ' '.join(p for p in parts if p.startswith('o '))):
            doubted.add(weighed.groups())
    assert ('begin', 'washing') in doubted & lasting   # the control: one that can be doubted is seen
    assert lasting - doubted == VACUOUS
