"""impossible_csv.py: the impossible catalog's runs and the golden set's, as CSV for the report page.

    python sitl/impossible_csv.py OUTDIR

Writes runs.csv (one row per scenario run: arm, round, scenario, its checks, goals, surprises, tool calls, refusals,
latency, tokens, errors), scenarios.csv (the catalog's metadata) and golden.csv (one row per golden round per arm).
"""
import csv
import pathlib
import sys

import yaml

sys.path.insert(0, 'sitl')
import real  # noqa: E402

ARMS = {'base': 'imp-base', 'v0': 'imp-v0', 'v2': 'imp-v2'}
GOLDEN = {'base': 'rt-base', 'v0': 'rt-v0', 'v1': 'rt-v1', 'v2': 'rt-v2c'}
KEYS = ['checks_ok', 'checks_n', 'goal_met', 'surprises', 'tool_calls', 'refusals', 'latency_s', 'prompt_tokens', 'errors']


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    meta = {}
    with open(out / 'scenarios.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['scenario', 'book', 'chapter', 'expect', 'holdout', 'golden_gap', 'about'])
        for p in sorted(pathlib.Path('sitl/real/impossible').glob('*/*.yaml')):
            d = yaml.safe_load(open(p))
            s = d.get('source') or {}
            meta[d['scenario']] = (s.get('book'), s.get('chapter'), d.get('expect'), bool(d.get('holdout')), bool(d.get('golden_gap')))
            w.writerow([d['scenario'], s.get('book'), s.get('chapter'), d.get('expect'), int(bool(d.get('holdout'))),
                        int(bool(d.get('golden_gap'))), ' '.join(str(d.get('about', '')).split())])
    with open(out / 'runs.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['arm', 'round', 'scenario', 'book', 'chapter', 'expect', 'holdout'] + KEYS)
        for arm, prefix in ARMS.items():
            for d in sorted(pathlib.Path('sitl/runs/real').glob(prefix + '-[0-9]*')):
                rnd = d.name.rsplit('-', 1)[1]
                for r in sorted(d.iterdir()):
                    if not (r / 'run.json').exists():
                        continue
                    try:
                        s = real.score(r)
                    except Exception as e:
                        print('skip', r, e, file=sys.stderr)
                        continue
                    b, ch, ex, ho, _ = meta.get(s['scenario'], (None, None, None, False, False))
                    w.writerow([arm, rnd, s['scenario'], b, ch, ex, int(ho)] + [s.get(k) if s.get(k) is not None else '' for k in KEYS])
    with open(out / 'golden.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['arm', 'round', 'goal_met', 'checks_ok', 'route_ok', 'route_n', 'tool_calls', 'refusals', 'prompt_tokens', 'latency_s', 'errors'])
        for arm, prefix in GOLDEN.items():
            dirs = sorted(pathlib.Path('sitl/runs/real').glob(prefix + '-[0-9]'))
            tot = real.totals(real.table([str(x) for x in dirs]))
            for k, t in sorted(tot.items()):
                w.writerow([arm, k.rsplit('-', 1)[1]] + [t.get(x) if t.get(x) is not None else '' for x in
                                                          ['goal_met', 'checks_ok', 'route_ok', 'route_n', 'tool_calls', 'refusals', 'prompt_tokens', 'latency_s', 'errors']])


if __name__ == '__main__':
    main()
