"""Audit the grounded consent default for every lasting deed. Policy approved 2026-12-02."""
import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
METISC = os.environ.get('METISC') or str(HERE / '../../perotheia-packages/metis-lang/src/metisc')
NEEDS_CONSENT = {('begin', 'cooking'), ('begin', 'procedure'), ('end', 'cleaning'), ('end', 'cooking'), ('end', 'procedure'),
           ('end', 'washing'), ('open', 'door'), ('open', 'lock'),
           # a closure (ha-alignment slice 2): opening one is lasting, so a door, a lock and a valve all ask
           ('open', 'closure'),
           # disarming an alarm lets people in (ha-alignment slice 5); arming it is mild
           ('disarm', 'guarding'), ('end', 'alarming'),
           # recording people asks; a mower begins and ends as any procedure, with a yes (ha-alignment slice 6)
           ('begin', 'watching'), ('begin', 'mowing'), ('end', 'mowing'), ('remove', 'appointment'), ('remove', 'cleaner'),
           ('remove', 'entry'), ('remove', 'food'), ('remove', 'plan'), ('remove', 'record'), ('remove', 'supply'),
           ('set', 'plan'), ('set', 'appointment'),
           ('publish', 'record'), ('publish', 'entry'), ('publish', 'plan'), ('publish', 'appointment'),
           # an automation definition is a plan (classes): a plan's lasting deeds ask for consent on it too
           ('set', 'automation_definition'), ('remove', 'automation_definition'), ('publish', 'automation_definition'),
           # forgetting a routine is not taken back (2026-12-06); keeping one, turning it off and running it are mild
           ('retire', 'automation_definition'),
           # what a person told her is a record: forgetting it and passing it on are lasting (2026-12-07); noting it is mild
           ('remove', 'statement'), ('publish', 'statement'),
           # the fields written before their providers (2026-12-09): their records are records (removing and passing
           # them on lasting, as an entry's); a journey reserved or released is bought or given up; a document revised
           ('remove', 'calendar'), ('remove', 'document_collection'), ('remove', 'document'), ('remove', 'feed'),
           ('remove', 'order'), ('remove', 'recipe'), ('remove', 'ticket'),
           ('publish', 'calendar'), ('publish', 'document_collection'), ('publish', 'document'), ('publish', 'feed'),
           ('publish', 'order'), ('publish', 'recipe'), ('publish', 'ticket'),
           ('reserve', 'journey'), ('reserve', 'leg'), ('release', 'journey'), ('release', 'leg'),
           ('revise', 'document'),
           # a messaging group made: its members see each other's numbers, and nobody's removal is hers (2026-12-13)
           ('add', 'group')}


def test_every_unchecked_lasting_deed_asks_for_consent():
    out = subprocess.run([METISC, '--wire', str(HERE / 'sim/world.llp')], check=True, capture_output=True, text=True,
                         env=dict(os.environ, METIS_CATALOG=str(HERE / 'sim'))).stdout
    lasting, weighed = set(), set()
    for line in out.splitlines():
        if not line.startswith(('E ', 'L ')):
            continue
        name = line.split(' ; ')[0].split()[-1]
        rule = name.split('[')[0]
        if rule not in {'admit_lasting', 'weigh_lasting'}:
            continue
        bindings = dict(re.findall(r'(\w+)=(\w+)', name))
        rows = lasting if rule == 'admit_lasting' else weighed
        rows.add((bindings['R'], bindings['D'], bindings['K']))
    home_owner = {(d, k) for r, d, k in lasting if r == 'owner'}
    assert home_owner == NEEDS_CONSENT | {('begin', 'washing'), ('begin', 'cleaning')}
    assert {row for row in lasting if row[0] == 'owner'} <= weighed
    assert {(d, k) for r, d, k in weighed if r != 'owner'} == {
        ('begin', 'washing'), ('begin', 'cleaning'),
        ('begin', 'mowing'),   # a procedure as cleaning is: weighed the same (ha-alignment slice 6)
    }
