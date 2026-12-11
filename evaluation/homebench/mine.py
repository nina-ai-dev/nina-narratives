#!/usr/bin/env python3
"""Mine a HomeBench corpus that run.py wrote (cases.jsonl, her nina.db beside it): why each case ended as it did.

    python3 evaluation/homebench/mine.py <corpus>                  # the report, aggregate counts only
    python3 evaluation/homebench/mine.py <corpus> --show 5         # + up to 5 cases per bucket (local reading only)
    python3 evaluation/homebench/mine.py <corpus> --vs <corpus2>   # + the same cases in another run, side by side
    python3 evaluation/homebench/mine.py <corpus> --json out.json  # the tables as JSON (for a notebook)

The report has seven parts:
  1. verdicts by case family (one request, 2..10 requests; normal, mix, unexist_*)
  2. capability: per device attribute the benchmark asks for, how often the household ended right, wrong, untouched,
     and whether she ever got it right anywhere in the corpus (never: a gap in her domains, not in her reasoning)
  3. causes: one primary cause per case (no call made, her rules refused, a tool error, partial, a wrong effect…)
  4. gap attribution: of the cases not exact, how many miss only attributes she never got right (her catalog's
     reach), only ones she did elsewhere (her reasoning or her cards), or both
  5. tools and rules: her tool calls by name and status, and her rules' results by rule (nina.db)
  6. her task loop (traced cases): requests per case, tokens, model time, steering, stop reasons, context size per
     request, by verdict
  7. claims: answers that say something was done while none of the case's calls did anything (a sentence match,
     checked by hand on one run; read the cases before quoting a count)

Nothing here judges words beyond that match; the verdicts are run.py's (the household's final state against the
answer key's). The corpus stays on the machine (README): print aggregates; --show is for reading on this machine and
is never committed or pasted into public places.
"""
import argparse
import bisect
import collections
import json
import re
import sqlite3
import statistics
from pathlib import Path

DONE = re.compile(r"\b(i've|i have|i just|is now|are now|now (?:on|off|set)|turned (?:on|off)|has been|have been|"
                  r"set (?:to|the)|switched|adjusted|started|stopped|changed|updated|increased|decreased|lowered|"
                  r"raised|opened|closed|paused|resumed)\b", re.I)
MODAL = re.compile(r"\b(can|could|would|will|shall|if|need|needs|want|like|let me know|should)\b", re.I)
NOT = re.compile(r"\b(not|no|nothing|none|never|didn't|did not|wasn't|weren't|haven't|hasn't|refused|rejected|can't|cannot|can not|couldn't|unable|not able|don't have|do not have|isn't|aren't|no way|"
                 r"not possible|not supported|sorry)\b", re.I)


def load(corpus):
    p = corpus / 'cases.traced.jsonl'
    if not p.exists():
        p = corpus / 'cases.jsonl'
    return [json.loads(l) for l in p.open() if l.strip()]


def family(t):
    m = re.match(r'multi(\d+)_(\w+)', t)
    return ('multi%s' % m.group(1), m.group(2)) if m else ('one', t)


def attr(k):
    """room.device.attribute → device.attribute"""
    return '.'.join(k.split('.')[1:])


def claims(text):
    """The sentences of an answer worded as done: a done-word, no refusal and no modal in the same sentence ("I can
    set it" and "I can't set it" are no claims). Checked by hand on two runs of the starter 72 (2026-12-11: 11 of 11 claims found, none of 12 honest "nothing
    was changed" taken)."""
    text = (text or '').replace('\u2019', "'").replace('\u2018', "'")
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text)
            if DONE.search(s) and not NOT.search(s) and not MODAL.search(s)]


def did_something(r):
    return any((t.get('result') or '').startswith(('done', 'sent')) for t in r['tools']) or bool(r.get('did'))


def rules_by_case(corpus, rows):
    """Her rules' results in each case's log range: [(rule name, status)], from nina.db (none: {})."""
    db = corpus / 'nina.db'
    if not db.exists():
        return {}
    c = sqlite3.connect('file:%s?mode=ro' % db, uri=True, timeout=10)
    res = [(s, json.loads(d or '{}')) for s, d in c.execute(
        "select seq, data from events where stream='reasoning' and kind='result' order by seq")]
    seqs = [s for s, _ in res]
    out = {}
    for r in rows:
        a, b = r.get('seq') or (0, -1)
        i, j = bisect.bisect_left(seqs, a), bisect.bisect_right(seqs, b)
        out[r['id']] = [(re.sub(r'\[.*', '', d.get('rule') or '?'), d.get('status') or '?') for _, d in res[i:j]]
    return out


def cause(r, rules):
    """One primary cause per case, first that holds."""
    if r['verdict'] == 'exact':
        return 'exact'
    if r['end'] != 'done':
        return 'task ' + r['end']
    text = r.get('result') or ''
    asked, missing = set(r.get('asked') or {}), set(r.get('missing') or {})
    if not did_something(r) and claims(text):
        return 'claims done, nothing done'
    if not r['tools']:
        if text.rstrip().endswith('?'):
            return 'no call: asks'
        return 'no call: says it cannot'
    if asked and missing and asked - missing:
        return 'partial'
    if r.get('extra'):
        return 'wrong effect (extra)'
    if set(r.get('did') or {}) & missing:
        return 'wrong value'
    st = [(t.get('result') or '').split(':')[0] for t in r['tools']]
    if any(t.get('error') for t in r['tools']) and not did_something(r):
        return 'tool error'
    if st and all(s == 'refused' for s in st):
        return 'rules refused'
    if did_something(r):
        return 'did, not what was asked'
    return 'called, nothing done'


def q(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return '-'
    return 'median %s, p90 %s, max %s' % (xs[len(xs) // 2], xs[min(len(xs) - 1, int(len(xs) * .9))], xs[-1])


def table(head, body):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    out += ['| ' + ' | '.join(str(c) for c in row) + ' |' for row in body]
    return '\n'.join(out)


def report(corpus, rows, rules, show, vs=None):
    J, P = {}, []
    say = P.append
    n = len(rows)
    V = collections.Counter(r['verdict'] for r in rows)
    say('# HomeBench corpus: %s\n\n%d cases: %s.\n' % (corpus.name, n, ', '.join('%s %d' % kv for kv in V.most_common())))

    say('## 1. Verdicts by family\n')
    fam = collections.defaultdict(collections.Counter)
    for r in rows:
        f, k = family(r['type'])
        fam[(k, f)][r['verdict']] += 1
    body = [(k, f, sum(c.values()), c['exact'], c['wrong'], c['beyond'], '%.0f%%' % (100 * c['exact'] / sum(c.values())))
            for (k, f), c in sorted(fam.items(), key=lambda x: (x[0][0], int(re.sub(r'\D', '', x[0][1]) or 1)))]
    say(table(['kind', 'requests', 'cases', 'exact', 'wrong', 'beyond', 'exact %'], body) + '\n')
    J['families'] = [dict(zip(['kind', 'requests', 'cases', 'exact', 'wrong', 'beyond'], b[:6])) for b in body]

    say('## 2. Capability: each attribute asked\n')
    cap = collections.defaultdict(collections.Counter)
    for r in rows:
        asked, missing, did = r.get('asked') or {}, r.get('missing') or {}, r.get('did') or {}
        for k in asked:
            a = attr(k)
            cap[a]['asked'] += 1
            cap[a]['right' if k not in missing else ('wrong value' if k in did else 'untouched')] += 1
        for k in r.get('extra') or {}:
            cap[attr(k)]['touched unasked'] += 1
    never = {a for a, c in cap.items() if c['asked'] and not c['right']}
    body = [(a, c['asked'], c['right'], c['wrong value'], c['untouched'], c['touched unasked'],
             'never' if a in never else '%.0f%%' % (100 * c['right'] / c['asked']))
            for a, c in sorted(cap.items(), key=lambda x: -x[1]['asked'])]
    say(table(['attribute', 'asked', 'right', 'wrong value', 'untouched', 'touched unasked', 'right %'], body))
    asked_total = sum(c['asked'] for c in cap.values())
    say('\n%d of %d attributes asked were never right anywhere (%d of %d asks).\n' % (
        len(never), len(cap), sum(cap[a]['asked'] for a in never), asked_total))
    J['capability'] = {a: dict(c) for a, c in cap.items()}

    say('## 3. Causes\n')
    C = {r['id']: cause(r, rules.get(r['id'], [])) for r in rows}
    cc = collections.Counter(C.values())
    by_kind = collections.defaultdict(collections.Counter)
    for r in rows:
        by_kind[family(r['type'])[1]][C[r['id']]] += 1
    kinds = sorted(by_kind)
    say(table(['cause', 'cases'] + kinds, [(k, v) + tuple(by_kind[x][k] for x in kinds) for k, v in cc.most_common()]) + '\n')
    J['causes'] = dict(cc)
    if show:
        for k, _ in cc.most_common():
            if k == 'exact':
                continue
            say('\n**%s** (local reading):\n' % k)
            for r in [r for r in rows if C[r['id']] == k][:show]:
                say('- `%s` %s\n  - asked: %s\n  - she: %s' % (r['id'], r['type'], r['input'][:240], (r.get('result') or '')[:300]))
        say('')

    say('## 4. Gap attribution (cases not exact, with an attribute asked)\n')
    g = collections.Counter()
    for r in rows:
        miss = {attr(k) for k in r.get('missing') or {}}
        if r['verdict'] == 'exact' or not miss:
            continue
        g['only never-right attributes' if miss <= never else
          'only attributes right elsewhere' if not miss & never else 'both'] += 1
    say(table(['what it missed', 'cases'], g.most_common()) + '\n')
    say('"Only never-right": her domains do not reach it (a card, a rule, a provider). "Right elsewhere": she can, and '
        'did not here (her reasoning, her slot filling, the household).\n')
    J['gaps'] = dict(g)

    say('## 5. Tools and rules\n')
    tc = collections.Counter()
    for r in rows:
        for t in r['tools']:
            st = 'error' if t.get('error') else (t.get('result') or '?').split(':')[0][:20]
            tc[(t['name'], st)] += 1
    say(table(['tool', 'status', 'calls'], [(a, b, v) for (a, b), v in tc.most_common()]))
    say('\nCases with no tool call: %d of %d.\n' % (sum(1 for r in rows if not r['tools']), n))
    rc = collections.Counter(x for rs in rules.values() for x in rs)
    if rc:
        say(table(['rule', 'status', 'results'], [(a, b, v) for (a, b), v in rc.most_common(30)]) + '\n')
    J['tools'] = {'%s %s' % k: v for k, v in tc.items()}
    J['rules'] = {'%s %s' % k: v for k, v in rc.items()}

    say('## 6. Her task loop (cases traced)\n')
    tr = [r for r in rows if r.get('loop')]
    say('%d of %d cases traced.\n' % (len(tr), n))
    if tr:
        body = []
        for v in ['all'] + sorted(V):
            s = tr if v == 'all' else [r for r in tr if r['verdict'] == v]
            if not s:
                continue
            body.append((v, len(s), q([len(r['loop']) for r in s]), q([sum(t['tokens_in'] or 0 for t in r['loop']) for r in s]),
                         q([sum(t['tokens_out'] or 0 for t in r['loop']) for r in s]),
                         q([round(sum(t['ms'] or 0 for t in r['loop']) / 1000, 1) for r in s])))
        say(table(['verdict', 'cases', 'requests', 'tokens in', 'tokens out', 'model s'], body))
        turns = [t for r in tr for t in r['loop']]
        say('\nStop reasons: %s. Steered requests: %d of %d.\n' % (
            dict(collections.Counter(t['stop'] for t in turns)), sum(1 for t in turns if t['steered']), len(turns)))
        per = collections.defaultdict(list)
        for r in tr:
            for i, t in enumerate(r['loop']):
                per[min(i + 1, 5)].append(t.get('sent_chars'))
        say(table(['request #', 'requests', 'chars sent'], [('%d%s' % (i, '+' if i == 5 else ''), len(per[i]), q(per[i]))
                                                          for i in sorted(per)]) + '\n')
        J['loop'] = {'cases': len(tr), 'requests': len(turns)}

    say('## 7. Claims\n')
    cl = [r for r in rows if not did_something(r)]
    cand = [r for r in cl if claims(r.get('result'))]
    say('%d cases did nothing; %d of them say something was done (a sentence with a done-word and no refusal or modal: '
        'checked by hand on two runs of 72: 11 of 11 found, no false hit; read them before quoting a count).\n' % (len(cl), len(cand)))
    if show:
        for r in cand[:show * 4]:
            say('- `%s` calls=%d: %s' % (r['id'], len(r['tools']), ' / '.join(claims(r.get('result')))[:300]))
        say('')
    cv = collections.Counter(r['verdict'] for r in cand)
    say('By verdict: %s. A claim in an exact case is a false word the household cannot show (a request for what the '
        'home lacks, answered "done").\n' % ', '.join('%s %d' % kv for kv in cv.most_common()))
    J['claims'] = {'did_nothing': len(cl), 'claims': len(cand), 'by_verdict': dict(cv)}

    if vs:
        name, other = vs
        say('## Beside %s (the same cases)\n' % name)
        o = {r['id']: r for r in other}
        same = [r for r in rows if r['id'] in o]
        tm = collections.Counter((r['verdict'], o[r['id']]['verdict']) for r in same)
        say(table(['here', 'there', 'cases'], [(a, b, v) for (a, b), v in sorted(tm.items())]))
        oc = {r['id']: cause(r, {}) for r in other}
        ct = collections.Counter((C[r['id']], oc[r['id']]) for r in same if C[r['id']] != oc[r['id']])
        say('\nCauses changed: %d of %d.\n' % (sum(ct.values()), len(same)))
        say(table(['here', 'there', 'cases'], [(a, b, v) for (a, b), v in ct.most_common(20)]) + '\n')
        for label, s in (('here', same), ('there', [o[r['id']] for r in same])):
            say('- %s: requests %d, task s %.0f, claims candidates %d' % (
                label, sum(len(x.get('loop') or []) for x in s), sum(x['secs']['task'] for x in s),
                sum(1 for x in s if not did_something(x) and claims(x.get('result')))))
        say('')
        J['vs'] = {'%s→%s' % k: v for k, v in tm.items()}
    return '\n'.join(P), J


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('corpus', type=Path)
    ap.add_argument('--vs', type=Path, help='another corpus over the same cases')
    ap.add_argument('--show', type=int, default=0, help='cases per bucket to print (local reading only)')
    ap.add_argument('--json', type=Path, help='write the tables as JSON here')
    a = ap.parse_args()
    rows = load(a.corpus)
    text, j = report(a.corpus, rows, rules_by_case(a.corpus, rows), a.show,
                     (a.vs.name, load(a.vs)) if a.vs else None)
    print(text)
    if a.json:
        a.json.write_text(json.dumps(j, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
