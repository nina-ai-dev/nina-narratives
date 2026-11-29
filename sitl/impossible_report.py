"""impossible_report.py: the impossible catalog's runs, per arm, as one JSON for the report page.

    python sitl/impossible_report.py OUT.json ARM=TAGPREFIX ...   e.g. base=imp-base v0=imp-v0 v2=imp-v2

Each arm's runs are sitl/runs/real/<prefix>-<n>/ (one directory per round). A scenario's score is its checks passed over
its checks (turns and goal); the catalog is a measure of reach, never an acceptance (sitl/real/impossible/BRIEF.md).
"""
import json
import pathlib
import statistics
import sys

import yaml

sys.path.insert(0, 'sitl')
import real  # noqa: E402

CAT = pathlib.Path('sitl/real/impossible')


def meta():
    out = {}
    for f in sorted(CAT.glob('*/*.yaml')):
        d = yaml.safe_load(open(f))
        out[d['scenario']] = {'book': (d.get('source') or {}).get('book'), 'chapter': (d.get('source') or {}).get('chapter'),
                              'expect': d.get('expect'), 'holdout': bool(d.get('holdout')), 'about': d.get('about', ''),
                              'license': d.get('license', ''), 'golden_gap': bool(d.get('golden_gap')),
                              'overlaps': d.get('overlaps') or []}
    return out


def arm(prefix):
    rows = {}
    for d in sorted(pathlib.Path('sitl/runs/real').glob(prefix + '-[0-9]*')):
        for r in sorted(d.iterdir()):
            if (r / 'run.json').exists():
                try:
                    s = real.score(r)
                except Exception as e:  # a run that did not finish is no score
                    print('skip', r, e, file=sys.stderr)
                    continue
                rows.setdefault(s['scenario'], []).append(s)
    return rows


def summary(rows):
    def med(k):
        vs = [s.get(k) for ss in rows.values() for s in ss if s.get(k) is not None]
        return statistics.median(vs) if vs else None
    ok = sum(s['checks_ok'] for ss in rows.values() for s in ss)
    n = sum(s['checks_n'] for ss in rows.values() for s in ss)
    runs = sum(len(ss) for ss in rows.values())
    goals = sum(s['goal_met'] for ss in rows.values() for s in ss)
    return {'runs': runs, 'checks_ok': ok, 'checks_n': n, 'check_rate': ok / n if n else None,
            'goal_rate': goals / runs if runs else None,
            'surprises': sum(s.get('surprises') or 0 for ss in rows.values() for s in ss),
            'tool_calls_per_run': sum(s.get('tool_calls') or 0 for ss in rows.values() for s in ss) / runs if runs else None,
            'refusals_per_run': sum(s.get('refusals') or 0 for ss in rows.values() for s in ss) / runs if runs else None,
            'route_ok': sum(s.get('route_ok') or 0 for ss in rows.values() for s in ss),
            'route_n': sum(s.get('route_n') or 0 for ss in rows.values() for s in ss),
            'latency_s': med('latency_s'), 'prompt_tokens_per_run': (sum(s.get('prompt_tokens') or 0 for ss in rows.values() for s in ss) / runs) if runs else None,
            'errors': sum(s.get('errors') or 0 for ss in rows.values() for s in ss)}


def main():
    out_path, arms = sys.argv[1], [a.split('=', 1) for a in sys.argv[2:]]
    m = meta()
    data = {'scenarios': m, 'arms': {}, 'per_scenario': {}}
    for name, prefix in arms:
        rows = arm(prefix)
        data['arms'][name] = {'prefix': prefix, 'summary': summary(rows)}
        groups = {}
        for sc, ss in rows.items():
            mm = m.get(sc, {})
            for key in ('book:' + str(mm.get('book')), 'expect:' + str(mm.get('expect')), 'holdout:' + str(mm.get('holdout'))):
                g = groups.setdefault(key, {'ok': 0, 'n': 0, 'runs': 0, 'goals': 0})
                for s in ss:
                    g['ok'] += s['checks_ok']; g['n'] += s['checks_n']; g['runs'] += 1; g['goals'] += s['goal_met']
            data['per_scenario'].setdefault(sc, {})[name] = {
                'rate': sum(s['checks_ok'] for s in ss) / max(1, sum(s['checks_n'] for s in ss)),
                'goals': sum(s['goal_met'] for s in ss), 'runs': len(ss),
                'surprises': sum(s.get('surprises') or 0 for s in ss),
                'tool_calls': statistics.mean([s.get('tool_calls') or 0 for s in ss])}
        data['arms'][name]['groups'] = groups
    json.dump(data, open(out_path, 'w'), indent=1)
    for name, a in data['arms'].items():
        s = a['summary']
        print('%-5s runs %3d  checks %4d/%-4d %.3f  goals %.3f  surprises %3d  calls/run %.2f  refusals/run %.2f  route %d/%d  lat %.2f' % (
            name, s['runs'], s['checks_ok'], s['checks_n'], s['check_rate'] or 0, s['goal_rate'] or 0, s['surprises'],
            s['tool_calls_per_run'] or 0, s['refusals_per_run'] or 0, s['route_ok'], s['route_n'], s['latency_s'] or 0))


if __name__ == '__main__':
    main()
