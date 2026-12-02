"""Audit the grounded consent default for every lasting deed. Policy approved 2026-12-02."""
import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
METISC = os.environ.get('METISC') or str(HERE / '../../perotheia-packages/metis-lang/src/metisc')
NEEDS_CONSENT = {('begin', 'cooking'), ('begin', 'procedure'), ('end', 'cleaning'), ('end', 'cooking'), ('end', 'procedure'),
           ('end', 'washing'), ('open', 'door'), ('open', 'lock'), ('remove', 'appointment'), ('remove', 'cleaner'),
           ('remove', 'entry'), ('remove', 'food'), ('remove', 'plan'), ('remove', 'record'), ('remove', 'supply')}


def test_every_unchecked_lasting_deed_asks_for_consent():
    out = subprocess.run([METISC, '--wire', str(HERE / 'sim/world.llp')], check=True, capture_output=True, text=True,
                         env=dict(os.environ, METIS_CATALOG=str(HERE / 'sim'))).stdout
    lasting, checked, deferred = set(), set(), set()
    for line in out.splitlines():
        if not line.startswith(('E ', 'L ')):
            continue
        name = line.split(' ; ')[0].split()[-1]
        rule = name.split('[')[0]
        if rule == 'admit_lasting':
            deeds = lasting
        elif rule == 'weigh_lasting':
            deeds = checked
        elif rule == 'consent_default':
            deeds = deferred
        else:
            continue
        bindings = dict(re.findall(r'(\w+)=(\w+)', name))
        deeds.add((bindings['D'], bindings['K']))
    assert lasting & checked == {('begin', 'washing'), ('begin', 'cleaning')}
    assert lasting - checked == NEEDS_CONSENT
    assert lasting <= deferred
