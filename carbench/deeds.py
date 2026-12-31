#!/usr/bin/env python3
"""Every deed the car's things have, asked of the car's rules by every role: go, held, turned away, or nothing.

    $METIS_PY carbench/deeds.py             compare with carbench/deeds.yaml; exit 1 on a difference
    $METIS_PY carbench/deeds.py --update    record what the rules answer now (read the diff before committing it)

A plugin of the car does nothing but deeds on the car's things, and ontology/fields/car.yaml says every one of them
(its rows are held to the signal set by ontology/test_car_field.py). So this asks for all plugins at once what
nina-testing's `test:plugin` asks for each of Nina Live's: asked(D,K) by asker(R), alone, in a fresh director, as her
host asks it. Which plugin carries a deed changes nothing here. An answer that hangs on the seed is a fault.
"""
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ontology'))
DIRECTOR = ROOT / 'workspaces/car/domains/director/director.llp'
FIELD = ROOT / 'ontology/fields/car.yaml'
GOLDEN = ROOT / 'carbench/deeds.yaml'
SEEDS = (1, 2, 3)
VERDICTS = ('turned_away', 'go', 'held')                 # nina-testing's judge reads them in this order


def roles():
    text = (ROOT / 'ontology/behavior/agency/facts.llp').read_text()
    return re.search(r'^type role \{([^}]*)\}', text, re.M).group(1).split()


def deeds():
    entities = yaml.safe_load(FIELD.read_text())['entities']
    rows = entities.items() if isinstance(entities, dict) else ((e.get('name'), e) for e in entities)
    return sorted({(d, e['class']) for _, e in rows for p in (e.get('properties') or {}).values() for d in p.get('deeds') or []})


def answer(job):
    import weights
    deed, cls, role = job
    seen = set()
    for seed in SEEDS:
        _, after = weights.sample(DIRECTOR, Counter([f'asked({deed},{cls})', f'asker({role})', 'act']), seed=seed)
        names = {a.split('(')[0] for a, n in after.items() if n > 0}
        verdict = next((v for v in VERDICTS if v in names), 'nothing')
        seen.add('doubted' if verdict == 'held' and 'doubt' in names else verdict)
    return job, seen.pop() if len(seen) == 1 else 'by the seed: ' + ', '.join(sorted(seen))


def main():
    jobs = [(d, k, r) for d, k in deeds() for r in roles()]
    with ProcessPoolExecutor(4) as pool:
        answers = list(pool.map(answer, jobs, chunksize=8))
    now = {}
    for (d, k, r), a in answers:
        now.setdefault(f'{d}({k})', {})[r] = a
    chance = [f'{d}({k}) by {r}: {a}' for (d, k, r), a in answers if a.startswith('by the seed')]
    if '--update' in sys.argv[1:]:
        GOLDEN.write_text('# What the car\'s rules answer to each deed, by who asks (carbench/deeds.py --update).\n' +
                          ''.join(f'{k}: {{{", ".join(f"{r}: {a}" for r, a in v.items())}}}\n' for k, v in now.items()))
    was = yaml.safe_load(GOLDEN.read_text())
    moved = [f'{k} by {r}: {(was.get(k) or {}).get(r)} -> {(now.get(k) or {}).get(r)}' for k in sorted(set(was) | set(now))
             for r in sorted(set(was.get(k) or {}) | set(now.get(k) or {})) if (was.get(k) or {}).get(r) != (now.get(k) or {}).get(r)]
    for line in chance + moved:
        print('  FAIL  ' + line)
    print(f'{len(now)} deeds, {len(answers)} answers, {len(SEEDS)} seeds each: ' + (f'{len(chance + moved)} FAIL' if chance or moved else 'ALL AS RECORDED'))
    return 1 if chance or moved else 0


if __name__ == '__main__':
    sys.exit(main())
