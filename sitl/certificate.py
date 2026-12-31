#!/usr/bin/env python3
"""The certificates of certify.sh's parts joined into one: sitl/certificate.py OUT.json PART.json ...

Certified only when every part is, all were made from one revision, and together they ran every piece there is
(certify.sh --all), every Nth of the scenarios among them. A job that did not run leaves a hole, and a hole is not a pass."""
import collections
import json
import subprocess
import sys
from pathlib import Path


def join(certs, pieces):
    ran, wrong = [r for c in certs for r in c['ran']], []
    shares = [r.split(':')[1] for r in ran if r.startswith('scenarios:')]
    of = {s.split('/')[1] for s in shares}
    if len(of) != 1 or sorted(int(s.split('/')[0]) for s in shares) != list(range(1, int(of.copy().pop()) + 1)):
        wrong.append('scenarios: the shares run are %s' % (sorted(shares) or 'none'))
    wrong += ['not run: ' + p for p in pieces if p not in ran]
    wrong += ['red: ' + ' '.join(c['ran']) for c in certs if not c['certified']]
    if len({c['catalog'] for c in certs}) != 1:
        wrong.append('made from different revisions: %s' % sorted({c['catalog'] for c in certs}))
    verdicts = collections.Counter()
    for c in certs:
        verdicts.update(c['scenarios'])
    return {'level': 'catalog', 'certified': not wrong, 'ran': sorted(ran), 'catalog': certs[0]['catalog'] if certs else None,
            'images': [i for c in certs for i in c['images']], 'scenarios': dict(verdicts),
            'tests': [t for c in certs if any(r.startswith('tests:') for r in c['ran']) for t in c['tests']],
            'metisc': certs[0]['metisc'] if certs else None}, wrong


if __name__ == '__main__':
    pieces = subprocess.run(['bash', str(Path(__file__).with_name('certify.sh')), '--all'], check=True, capture_output=True, text=True).stdout.split()
    cert, wrong = join([json.loads(Path(p).read_text()) for p in sys.argv[2:]], pieces)
    Path(sys.argv[1]).write_text(json.dumps(cert, indent=1))
    print('\n'.join(wrong + ['certified' if cert['certified'] else 'NOT certified', str(cert['scenarios'])]))
    sys.exit(0 if cert['certified'] else 1)
