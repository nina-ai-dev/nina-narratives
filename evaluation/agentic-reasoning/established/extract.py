"""Extract pinned source data only. No agent, simulator or scorer is invoked."""

import argparse
import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
REV = '6d650caa19ba061e8790fc0f78f506169d029e4e'
SOURCES = {
    'test_data.jsonl': 'db2b4e023af6166dceb49c079083942aabb67c202286891c290a5e7932f7d58f',
    'home_status_method.jsonl': 'bd04c02c7ed1c1585e5588f7cd28232994c13eb93d1d3a1995b6bb8e1d69873a',
    '2604.16813v3.pdf': '7e1b0452a9dcc0429aee1567af775eba064fd8bad537b0831e89cd80dc6f9b98',
    '2606.01912v1.pdf': '222ba1b2e0ec75d3022279f4265a35dcab059ea21f8daac7e8eb0fae011ca03e',
}


def acquire(name, cache):
    path = cache / name
    if not path.exists():
        if name.endswith('.pdf'):
            url = 'https://arxiv.org/pdf/' + path.stem
        else:
            url = f'https://raw.githubusercontent.com/BITHLP/HomeBench/{REV}/dataset/{name}'
        with urlopen(url, timeout=120) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != SOURCES[name]:
            raise ValueError(f'Unexpected bytes from {url}')
        path.write_bytes(data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCES[name]:
        raise ValueError(f'Unexpected bytes in {path}')
    return path


def rows(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def dump_rows(path, records):
    with path.open('w') as stream:
        for record in records:
            print(json.dumps(record, ensure_ascii=False), file=stream)


def extract(cache, out):
    paths = {name: acquire(name, cache) for name in SOURCES}
    tests = rows(paths['test_data.jsonl'])
    homes = rows(paths['home_status_method.jsonl'])
    home_ids = {row['home_id'] for row in homes}
    if len(home_ids) != len(homes) or len({r['id'] for r in tests}) != len(tests):
        raise ValueError('Non-unique source key')
    if any(row['home_id'] not in home_ids for row in tests):
        raise ValueError('Missing household context')
    dump_rows(out / 'homes.jsonl', homes)
    dump_rows(out / 'requests.jsonl', ({k: row[k] for k in ('id', 'home_id', 'input')} for row in tests))
    dump_rows(out / 'keys.jsonl', ({k: row[k] for k in ('id', 'type', 'output')} for row in tests))
    groups = defaultdict(list)
    for row in tests:
        groups[row['type']].append(row)
    selection = []
    for category, group in sorted(groups.items()):
        selected = sorted(group, key=lambda row: hashlib.sha256(row['id'].encode()).digest())[:3]
        selection.extend({'id': row['id'], 'home_id': row['home_id'], 'type': category} for row in selected)
    dump_rows(out / 'starter.jsonl', selection)
    selected_ids = {row['id'] for row in selection}
    contexts = {home['home_id']: home for home in homes}
    dump_rows(out / 'starter-briefs.jsonl', (
        {'id': row['id'], 'request': row['input'], 'household': contexts[row['home_id']]}
        for row in tests if row['id'] in selected_ids
    ))
    for paper, excerpts in {
        '2604.16813v3': [('personal-feature', '   FR\n', '   PG\n'),
                        ('personal-yoga', 'Plan Generation Example 1 Situation.', 'Program 3: Relaxing Ambience Mode')],
        '2606.01912v1': [('smh-threshold', ' State-dependent         “Set all lights', ' Room-dependent'),
                        ('smh-rooms', ' Room-dependent          “Except for rooms', ' Top-N Selection'),
                        ('smh-ranking', ' Top-N Selection         “Set the two fans', 'TC3: Ambiguous Intent.')],
    }.items():
        body = subprocess.check_output(['pdftotext', '-layout', paths[paper + '.pdf'], '-'], text=True)
        for label, start, end in excerpts:
            if body.count(start) != 1:
                raise ValueError(f'Ambiguous source span for {label}')
            left = body.index(start)
            right = body.index(end, left)
            if label == 'personal-yoga':
                right = body.index('PersonalHomeBench: Evaluating Agents', right)
            (out / (label + '.txt')).write_text(body[left:right].strip() + '\n')
    print(f'{len(tests)} official test records, {len(homes)} homes, {len(selection)} starter IDs, five paper excerpts.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=HERE / 'local' / 'source')
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    target = HERE / 'local'
    target.mkdir(exist_ok=True)
    extract(args.cache, target)
