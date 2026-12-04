"""The model's report over the book test set: every scenario with utterances, run once with a local model.

    source ~/.cache/nina-sitl/pinned/env.sh
    python3 sitl/llm_eval.py [--model gpt-oss:20b] [SCENARIO ...]

Not certification (sitl/llm.py). Writes sitl/runs/llm-<model>.json: per utterance the expected atom, the model's
answer and atom, the score (same | other | none) and the time; per scenario its findings, which may differ from the
oracle's because a wrong intent has consequences; and the totals. The test set is meant to be hard.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def with_utterances(args):
    if args:
        return [Path(a).resolve() for a in args]
    found = sorted(ROOT.glob('workspaces/*/scenarios/**/*.yaml')) + sorted(ROOT.glob('devices/scenarios/**/*.yaml'))
    return [p for p in found if 'kind: utterance' in p.read_text()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('scenario', nargs='*')
    ap.add_argument('--model', default='gpt-oss:20b')
    a = ap.parse_args()
    tag = re.sub(r'[^A-Za-z0-9.]+', '_', a.model)
    rows, per = [], {}
    for sc in with_utterances(a.scenario):
        r = subprocess.run([str(ROOT / 'sitl/run.sh'), str(sc), '--llm', a.model], capture_output=True, text=True)
        runs = sorted((ROOT / 'sitl/runs').glob('%s*-llm-%s/summary.json' % (sc.read_text().split('scenario:')[1].split()[0], tag)))
        if not runs:
            per[str(sc.relative_to(ROOT))] = {'error': (r.stderr or r.stdout).strip().splitlines()[-1:]}
            continue
        s = json.loads(runs[-1].read_text())
        us = s.get('utterances', [])
        rows += us
        per[str(sc.relative_to(ROOT))] = {'utterances': len(us), 'same': sum(u['score'] == 'same' for u in us),
                                         'findings': sorted({f.get('monitor') or f['slug'] for f in s['findings']}),
                                         'llm': s.get('llm')}
    total = {k: sum(u['score'] == k for u in rows) for k in ('same', 'other', 'none')}
    report = {'model': a.model, 'utterances': len(rows), **total,
              'accuracy': round(total['same'] / len(rows), 3) if rows else None,
              'scenarios': per, 'rows': rows}
    out = ROOT / 'sitl/runs' / ('llm-%s.json' % tag)
    out.write_text(json.dumps(report, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: report[k] for k in ('model', 'utterances', 'same', 'other', 'none', 'accuracy')}))
    for name, p in per.items():
        print(' ', name, p)


if __name__ == '__main__':
    main()
