#!/usr/bin/env python3
"""EXPERIMENT: the lemmas over every wish her tables can pose (evaluation/loop/member).

    python3 matrix.py [member.llp]

For each quality at low and at high, with no cause known and with each occurrence her influence table says pushes it
there: the wish is asserted on a fresh member, `query satisfied(...) 40` is asked before anything runs (the exact
marginal: can her rules reach it by themselves), then `run 150`. One row a case: the query's answer, the rule firings
until it settled, and how it ended (satisfied; given up: her own stop, said; waiting for a person's word: asks; a deed out: doing; or nothing).
METIS: the metis shell (default: perotheia-packages' .venv).
"""
import os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ONT = os.path.join(HERE, '..', '..', '..', 'ontology')
METIS = os.environ.get('METIS') or os.path.expanduser('~/repo/perotheia-packages/.venv/bin/metis')
world = sys.argv[1] if len(sys.argv) > 1 else 'member.llp'
pushes = re.findall(r'pushes\((\w+), (\w+), (\w+)\)\.', open(os.path.join(ONT, 'behavior/influence/facts.llp')).read())
cases = []
for q in 'temperature humidity light noise freshness'.split():
    for l in ('low', 'high'):
        cases.append((q, l, None))
        cases += [(q, l, k) for k, pq, pl in pushes if (pq, pl) == (q, l)]
print('| quality | level | going on | query satisfied | firings | ended |\n|---|---|---|---|---|---|')
def case(c):
    q, l, k = c
    script = f'assert level_is({q},here,{l})\n' + (f'assert at({k},here)\n' if k else '') + \
        f'assert wish({q})\nquery satisfied(wish,{q},fair) 40\nrun 150\nlog\nstate\n'
    out = subprocess.run([METIS, world], input=script, capture_output=True, text=True, cwd=HERE, timeout=1800).stdout
    p = re.search(r'P\[satisfied[^\]]*\] = ([0-9.e-]+)', out)
    fired = [m for m in re.findall(r'^\s*\d+\. (\S+)', out, re.M) if m != 'tick']
    state = out.rsplit('llp> stage', 1)[-1]
    atoms = re.findall(r'[a-z_]+\([^)]*\)', state)
    end = 'satisfied' if any(a.startswith('satisfied(') for a in atoms) else \
        'given up' if any(a.startswith('given_up(') for a in atoms) else \
        'asks: ' + ', '.join(a for a in atoms if a.startswith('asks(')) if any(a.startswith('asks(') for a in atoms) else \
        'deed out: ' + ', '.join(a for a in atoms if a.startswith('doing(')) if any(a.startswith('doing(') for a in atoms) else 'nothing'
    did = ', '.join(a for a in atoms if a.startswith('did('))
    return end, f"| {q} | {l} | {k or '-'} | {p.group(1) if p else '?'} | {len(fired)} | {end}{' by ' + did if did and end == 'satisfied' else ''} |"


tot = {}
with ThreadPoolExecutor(int(os.environ.get('JOBS', '6'))) as pool:   # each case is its own shell: the rows keep their order
    for end, row in pool.map(case, cases):
        print(row, flush=True)
        tot[end.split(':')[0]] = tot.get(end.split(':')[0], 0) + 1
print('\n' + ', '.join(f'{k} {v}' for k, v in sorted(tot.items())), f'of {len(cases)}')
