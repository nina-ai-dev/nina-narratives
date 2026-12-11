"""HomeBench through a running Nina (the maintainer, 2026-12-11: "a log and trace database … should not be lost").

    python3 evaluation/homebench/run.py LOCAL OUT [--ids FILE] [--limit N] [--case-timeout S]

LOCAL is the agentic-reasoning suite's extraction (requests.jsonl, homes.jsonl, keys.jsonl; HomeBench's data stays on
this machine); OUT a new directory for the run's corpus. Needs:

- a Home Assistant with ha/custom_components/homebench and LOCAL's homes.jsonl in <config>/homebench/ (HA_URL, default
  http://127.0.0.1:8123; HA_TOKEN, a token's file, never printed);
- a bench Nina prepared by nina-live scripts/harness/office.sh with PREMISES=house HOME_PROVIDER=ha TASKS=local
  TYPED=1 (NINA_HARNESS: that office.sh; DIR, PANEL_PORT, MPD_PORT as it was prepared with).

Per household (cases sorted by it): homebench.load, then her restart (her map discovered anew). Per case: the
household reset, a beat for her world to read it, the request typed to her task runner (her panel's task action),
her task's end awaited, the household's final state read back. Each case's row in OUT/cases.jsonl: the request, its
key, her task (id, result, tools called, turns), the state's changes against the start and against what the key's
calls would leave, a verdict, timings, and the seq range of her events in her log. At the end her log (nina.db), her
process log and the sources are copied into OUT. Nothing is graded away: a refusal, a timeout or a crash is a row.
"""
import argparse
import ast
import copy
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HA = os.environ.get('HA_URL', 'http://127.0.0.1:8123')
TOKEN = Path(os.path.expanduser(os.environ.get('HA_TOKEN', '~/.config/nina/plugins/home-assistant/token'))).read_text().strip()
HARNESS = os.environ.get('NINA_HARNESS')
DIR = Path(os.path.expanduser(os.environ.get('DIR', '~/nina-harness/homebench')))
PANEL = 'http://127.0.0.1:%s' % os.environ.get('PANEL_PORT', '18881')
DB = DIR / '.local/share/nina/nina.db'
END = ('done', 'failed', 'stopped', 'limit')


def post(url, body, headers=None, timeout=60):
    h = {'Content-Type': 'application/json', **(headers or {})}
    r = urllib.request.Request(url, json.dumps(body).encode(), h, method='POST')
    return urllib.request.urlopen(r, timeout=timeout).read().decode()


def ha(service, body=None, response=False):
    url = '%s/api/services/homebench/%s%s' % (HA, service, '?return_response' if response else '')
    out = post(url, body or {}, {'Authorization': 'Bearer ' + TOKEN})
    return json.loads(out)['service_response'] if response else None


def rows(path):
    return [json.loads(line) for line in open(path) if line.strip()]


# --- the key's calls as the state they would leave ---------------------------------------------------------------

SETS = {'set_brightness': 'brightness', 'set_color': 'color', 'set_temperature': 'temperature', 'set_mode': 'mode',
        'set_fan_speed': 'fan_speed', 'set_speed': 'speed', 'set_swing': 'swing', 'set_degree': 'degree',
        'set_intensity': 'intensity', 'set_interval': 'interval', 'set_volume': 'volume', 'set_song': 'song',
        'set_artist': 'artist', 'set_style': 'style'}
STATES = {'turn_on': 'on', 'turn_off': 'off', 'open': 'open', 'close': 'closed', 'play': 'playing', 'pause': 'paused',
          'stop': 'stopped', 'pack': 'empty'}


def calls(output):
    out, buf = [], ''
    for part in output.strip("' \n").split(','):
        buf = (buf + ',' + part) if buf else part
        if buf.count('(') == buf.count(')') and buf.count('[') == buf.count(']'):
            if buf.strip():
                out.append(buf.strip())
            buf = ''
    return out


def bench_of(status):
    """HomeBench's home_status in the form homebench.state answers: {room: {device: {state, attributes: {k: {value}}}}}."""
    out = {}
    for room, devs in status.items():
        for kind, raw in devs.items():
            if isinstance(raw, dict) and 'state' in raw:
                out.setdefault(room, {})[kind] = {'state': raw['state'], 'attributes': {
                    k.strip(): {'value': v.get('value')} for k, v in (raw.get('attributes') or {}).items() if isinstance(v, dict)}}
    return out


def expected(start, output):
    """The state the key's calls leave: (state, the calls it could not apply, error_input count)."""
    s, odd, errors = copy.deepcopy(start), [], 0
    for c in calls(output):
        if c == 'error_input':
            errors += 1
            continue
        g = re.match(r'(\w+)\.(\w+)\.(\w+)\((.*)\)$', c)
        if not g or g.group(1) not in s or g.group(2) not in s[g.group(1)]:
            odd.append(c)
            continue
        room, dev, op, args = g.groups()
        d = s[room][dev]
        if op in STATES:
            d['state'] = STATES[op]
        elif op in SETS:
            try:
                v = ast.literal_eval('(%s,)' % args)[0] if args.strip() else None
            except (ValueError, SyntaxError):
                v = args.strip()
            d['attributes'].setdefault(SETS[op], {})['value'] = list(v) if isinstance(v, tuple) else v
        else:
            odd.append(c)
    return s, odd, errors


def flat(s):
    out = {}
    for room, devs in s.items():
        for dev, d in devs.items():
            out['%s.%s.state' % (room, dev)] = d['state']
            for k, v in d['attributes'].items():
                val = v.get('value')
                out['%s.%s.%s' % (room, dev, k)] = round(float(val), 1) if isinstance(val, (int, float)) else val
    return out


def diff(a, b):
    fa, fb = flat(a), flat(b)
    return {k: [fa.get(k), fb.get(k)] for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)}


# --- her side -----------------------------------------------------------------------------------------------------

def harness(verb):
    subprocess.run(['bash', HARNESS, verb], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)


def db():
    return sqlite3.connect('file:%s?mode=ro' % DB, uri=True, timeout=10)


def last_seq():
    with db() as c:
        return c.execute('select coalesce(max(seq),0) from events').fetchone()[0]


def turn_of(d):
    """A task "turn" event (nina-live tasks.trace) in brief: the request's size and what came back. The whole event,
    her thinking and what was put before the transcript included, stays in nina.db."""
    u, sent = d.get('usage') or {}, d.get('sent') or {}
    return {'turn': d.get('turn'), 'ms': d.get('ms'), 'stop': d.get('stop'), 'calls': [c.get('name') for c in d.get('calls') or []],
            'tokens_in': u.get('in'), 'tokens_out': u.get('out'), 'reasoning_tokens': u.get('reasoning'),
            'thinking_chars': len(d.get('thinking') or ''), 'text_chars': len(d.get('text') or ''),
            'sent_messages': sent.get('messages'), 'sent_chars': sent.get('chars'), 'tool_results': sent.get('tool_results'),
            'pre_chars': sum(len(p) for p in sent.get('pre') or []), 'steered': d.get('steered')}


def metis_side(first, last):
    """What her rules and her world did within a case: events by stream:kind (her task's and her dialog's aside), and
    the rules' results by status."""
    out, status = {}, {}
    with db() as c:
        for stream, kind, n in c.execute('select stream, kind, count(*) from events where seq between ? and ? and stream '
                                         "not in ('task', 'dialog') group by 1, 2", (first, last)):
            out['%s:%s' % (stream, kind)] = n
        for (data,) in c.execute("select data from events where seq between ? and ? and stream = 'reasoning' and "
                                 "kind = 'result'", (first, last)):
            st = json.loads(data or '{}').get('status') or '?'
            status[st] = status.get(st, 0) + 1
    return {'events': out, 'results': status}


def await_task(since, timeout):
    """Her typed task's id, then its end: (task id, end event, tools, turns traced, last seq)."""
    end = time.time() + timeout
    tid, tools, turns = None, [], []
    while time.time() < end:
        with db() as c:
            for seq, stream, kind, key, data in c.execute(
                    'select seq, stream, kind, key, data from events where seq > ? order by seq', (since,)):
                since = seq
                d = json.loads(data or '{}')
                if kind == 'typed_task' and tid is None:
                    tid = d.get('task')
                elif stream == 'task' and tid and key == tid and kind == 'tool':
                    tools.append({'name': d.get('name'), 'args': d.get('args'), 'error': d.get('error'),
                                  'result': (d.get('result') or '')[:600]})
                elif stream == 'task' and tid and key == tid and kind == 'turn':
                    turns.append(turn_of(d))
                elif stream == 'task' and tid and key == tid and kind in END:
                    return tid, dict(d, kind=kind), tools, turns, since
        time.sleep(0.5)
    return tid, {'kind': 'timeout'}, tools, turns, since


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('local', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--ids', type=Path, help='the cases (jsonl with "id"); default: every request')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--case-timeout', type=int, default=330)
    ap.add_argument('--settle', type=float, default=3.0, help='seconds for her world to read a reset household')
    a = ap.parse_args()
    if not HARNESS:
        sys.exit('NINA_HARNESS: nina-live scripts/harness/office.sh')
    a.out.mkdir(parents=True, exist_ok=False)
    requests = {r['id']: r for r in rows(a.local / 'requests.jsonl')}
    keys = {k['id']: k for k in rows(a.local / 'keys.jsonl')}
    homes = {h['home_id']: h for h in rows(a.local / 'homes.jsonl')}
    ids = [r['id'] for r in rows(a.ids)] if a.ids else list(requests)
    ids.sort(key=lambda i: (requests[i]['home_id'], i))
    if a.limit:
        ids = ids[:a.limit]
    (a.out / 'run.json').write_text(json.dumps({'cases': len(ids), 'ids': str(a.ids), 'started': time.strftime('%FT%T%z'),
                                                'harness': HARNESS, 'dir': str(DIR), 'ha': HA}, indent=1) + '\n')
    out = open(a.out / 'cases.jsonl', 'a')
    home = None
    for n, i in enumerate(ids, 1):
        case, key = requests[i], keys[i]
        t0 = time.time()
        if case['home_id'] != home:
            harness('stop')
            ha('load', {'home_id': case['home_id']})
            harness('start')
            home = case['home_id']
        ha('load', {'home_id': home})             # the same household: its states reset
        time.sleep(a.settle)
        start = ha('state', response=True)['home_status']
        since = last_seq()
        t1 = time.time()
        try:
            post(PANEL + '/api/do', {'action': 'task', 'arg': case['input']})
            tid, end, tools, turns, last = await_task(since, a.case_timeout)
        except (urllib.error.URLError, OSError) as e:
            tid, end, tools, turns, last = None, {'kind': 'error', 'error': str(e)}, [], [], since
        t2 = time.time()
        time.sleep(2)                             # what she sent, reported back
        final = ha('state', response=True)['home_status']
        want, odd, errors = expected(bench_of(homes[home]['home_status']), key['output'])
        did, asked = diff(start, final), diff(start, want)
        missing = {k: v for k, v in asked.items() if flat(final).get(k) != v[1]}
        extra = {k: v for k, v in did.items() if k not in asked}
        verdict = 'exact' if not missing and not extra and not odd else 'beyond' if odd and not did else 'wrong'
        row = {'id': i, 'type': key.get('type'), 'home': home, 'input': case['input'], 'key': key['output'],
               'task': tid, 'end': end.get('kind'), 'result': end.get('result') or end.get('error'),
               'turns': end.get('turns'), 'calls': end.get('calls'), 'tools': tools,
               'asked': asked, 'did': did, 'missing': missing, 'extra': extra, 'key_unapplied': odd,
               'error_inputs': errors, 'verdict': verdict, 'seq': [since + 1, last],
               'loop': turns, 'metis': metis_side(since + 1, last),
               'secs': {'setup': round(t1 - t0, 1), 'task': round(t2 - t1, 1)}}
        out.write(json.dumps(row, ensure_ascii=False) + '\n')
        out.flush()
        print('%3d/%d %-32s %-6s %-6s %5.1fs %s' % (n, len(ids), i, row['end'], verdict, t2 - t1,
                                                    (row['result'] or '')[:90].replace('\n', ' ')), flush=True)
    harness('stop')
    for f, name in ((DB, 'nina.db'), (DIR / 'nina.log', 'nina.log'), (DIR / 'sources.txt', 'sources.txt'),
                    (DIR / 'nina/nina.yaml', 'nina.yaml'), (DIR / '.local/share/nina/home.discovery.json', 'last.discovery.json')):
        if f.exists():
            shutil.copy2(f, a.out / name)
    for f in ('nina.db-wal', 'nina.db-shm'):
        if (DB.parent / f).exists():
            shutil.copy2(DB.parent / f, a.out / f)
    print('corpus: %s' % a.out)


if __name__ == '__main__':
    main()
