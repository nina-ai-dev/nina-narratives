#!/usr/bin/env python3
"""Her reasoning loop, read from her event log (nina.db): did what was said reach her rules, did her rules' verdicts
steer her task's model, and did what came of it reach the person.

    evaluation/loop/trace.py DB                    the funnel over the whole log: aggregate counts only
    evaluation/loop/trace.py DB --turn N|last      one turn of her voice (dialog `turn`), its chain stage by stage
    evaluation/loop/trace.py DB --task ID          one task's chain (a typed benchmark case has no voice turn)
    evaluation/loop/trace.py DB --seq A:B          the funnel, or with --chain the chain, of a range of her log
    evaluation/loop/trace.py DB --json OUT         the funnel's numbers as JSON
    evaluation/loop/trace.py DB --model            with a chain: what each request to her task's model held

The chain's stages (nina-live core/loop.go, core/pursuit.go, core/loopnarrate.go; ontology/LOOP.md):

  heard      her voice's turn, and the tool it called (dialog turn, tool)
  gate       the dialogue gate took the call (gate claim, verdict)
  lift       what was said became a statement about the place (ontology lift)
  rules      her director was asked (ontology tick-question): how often, and what it left
  pursuit    her rules took a wish or a question up (ontology pursuit), her planner's way (planned)
  body       the task that is the pursuit's body (ontology act | search; task created)
  rounds     each step of the task judged by her rules (ontology round: gain, verdict, the rule's own sentence), and
             the sentence handed to the model (task steered by rules)
  model      the requests to her task's model: which model, time, tokens, what was put before, failures, fallbacks
  deeds      her task's calls judged by her rules (ontology gate), the rules' results, the calls made
  end        the task's end and what her loop made of it (task done; ontology acted | searched | reached)
  person     what reached the person: her voice's reply to the turn, and what she said afterwards by herself

A stage is `seen` when its events are in the chain, `-` when none is (a plain request reaches her rules' deeds with
no lift and no pursuit: which stages a case should reach is the reader's to say). This reads counts and her own log
lines; it judges no words.

A person's log holds what was said in a home: print aggregates from it, and a chain only for reading on the machine.
"""
import argparse
import collections
import json
import sqlite3
import sys

STAGES = ['heard', 'gate', 'lift', 'rules', 'pursuit', 'body', 'rounds', 'model', 'deeds', 'end', 'person']
QUIET = {'settle', 'vad_noise', 'host_state', 'persona', 'floor'}


def rows(db, a=None, b=None):
    q, args = 'select seq, at, stream, kind, key, data from events', []
    if a is not None:
        q += ' where seq >= ? and seq <= ?'
        args = [a, b]
    for seq, at, stream, kind, key, data in db.execute(q + ' order by seq', args):
        if kind in QUIET:
            continue
        try:
            d = json.loads(data)
        except ValueError:
            d = {}
        yield {'seq': seq, 'at': at, 'stream': stream, 'kind': kind, 'key': key or '', 'd': d if isinstance(d, dict) else {}}


def stage_of(e):
    s, k, d = e['stream'], e['kind'], e['d']
    if s == 'dialog' and k in ('turn', 'typed', 'heard'):
        return 'heard'
    if s == 'dialog' and k == 'tool':
        return 'heard'
    if s == 'gate' and k in ('claim', 'verdict'):
        return 'gate' if d.get('by', 'voice') != 'task' else 'deeds'
    if s == 'ontology':
        return {'lift': 'lift', 'tick-question': 'rules', 'pursuit': 'pursuit', 'planned': 'pursuit', 'act': 'body',
                'search': 'body', 'round': 'rounds', 'gate': 'deeds', 'acted': 'end', 'searched': 'end',
                'reached': 'end', 'idea': 'pursuit', 'joined': 'rules', 'gap': 'lift', 'said': 'person',
                'carried': 'deeds', 'advice': 'pursuit', 'unnamed': 'lift', 'level': 'lift'}.get(k)
    if s == 'task':
        return {'created': 'body', 'steered': 'rounds', 'turn': 'model', 'fallback': 'model', 'tool': 'deeds',
                'done': 'end', 'failed': 'end', 'accounted': 'model'}.get(k)
    if s == 'reasoning' and k in ('result', 'event', 'error'):
        return 'deeds'
    if s == 'call':
        return 'deeds'
    if s == 'dialog' and k in ('reply_done', 'no_reply', 'said', 'note'):
        return 'person'
    return None


def clip(x, n=150):
    x = ' '.join(str(x).split())
    return x if len(x) <= n else x[:n - 1] + '…'


def line(e):
    s, k, d = e['stream'], e['kind'], e['d']
    if s == 'dialog' and k == 'turn':
        return 'turn %s: "%s"' % (d.get('turn'), clip(d.get('text'), 110))
    if s == 'dialog' and k == 'tool':
        r = d.get('result')
        return 'her voice called %s %s -> %s' % (d.get('name'), clip(json.dumps(d.get('args')), 90),
                                               clip(r.get('text', r) if isinstance(r, dict) else r, 170))
    if s == 'gate' and k == 'claim':
        p = d.get('proposal') or {}
        return 'claim by %s: %s %s' % (d.get('by'), p.get('tool'), clip(json.dumps(p.get('args')), 90))
    if s == 'gate' and k == 'verdict':
        return 'verdict: %s %s %s' % (d.get('tool'), d.get('outcome'), clip(d.get('reason'), 80))
    if s == 'ontology' and k == 'tick-question':
        return 'asked %s -> left %s' % (clip(' '.join(a for a in d.get('atoms', []) if not a.startswith(('level_is', 'quiet'))), 80),
                                        clip(' '.join(a for a in d.get('left', []) if not a.startswith(('level_is', 'quiet', 'asker'))), 110))
    if s == 'ontology' and k == 'round':
        return 'round: gain=%s verdict=%s left=%s patience=%s said "%s"' % (d.get('gain') or 'none', d.get('verdict'), d.get('left'),
                                                                            d.get('patience'), clip(d.get('said'), 90))
    if s == 'ontology' and k == 'gate':
        return 'her rules on %s %s as %s: %s %s' % (d.get('domain'), d.get('verb'), d.get('role'), d.get('what'), d.get('why') or '')
    if s == 'task' and k == 'turn':
        u, sent = d.get('usage') or {}, d.get('sent') or {}
        calls = ', '.join(c.get('name', '?') for c in d.get('calls') or []) or ('words' if d.get('text') else 'nothing')
        err = ' ERROR ' + clip(d.get('error'), 70) if d.get('error') else ''
        return 'request %s to %s: %s ms, in %s out %s tokens, %s messages %s chars -> %s%s' % (
            d.get('turn', '?'), d.get('model'), d.get('ms'), u.get('in', '?'), u.get('out', '?'), sent.get('messages', '?'),
            sent.get('chars', '?'), calls, err)
    if s == 'task' and k == 'steered':
        return 'handed to the model (%s): "%s"' % (d.get('by'), clip(d.get('words'), 170))
    if s == 'task' and k == 'tool':
        return 'task called %s -> %s' % (d.get('name'), clip(d.get('result'), 170))
    if s == 'task' and k == 'created':
        return 'task %s: %s' % (e['key'], clip(d.get('goal'), 150))
    if s == 'task' and k in ('done', 'failed'):
        return 'task %s %s after %s requests, %s calls: "%s"' % (e['key'], k, d.get('turns'), d.get('calls'), clip(d.get('result') or d.get('error'), 150))
    if s == 'task' and k == 'fallback':
        return 'FALLBACK to %s: %s' % (d.get('model'), clip(d.get('error'), 90))
    if s == 'reasoning':
        return 'her rules: %s %s (%s)' % (d.get('status', k), clip(d.get('line') or d.get('text'), 100), d.get('rule', ''))
    if s == 'dialog' and k == 'reply_done':
        return 'she said: "%s"' % clip(d.get('said'), 170)
    return '%s %s' % (k, clip(json.dumps(d), 170))


def window(db, turn=None, task=None):
    """→ (first seq, last seq) of a chain: a voice turn up to the next turn or the end of the tasks it started; or a
    task from its creation to its end."""
    if task:
        r = db.execute("select min(seq), max(seq) from events where stream='task' and key=?", (task,)).fetchone()
        if r[0] is None:
            sys.exit('no task %s' % task)
        a = db.execute("select max(seq) from events where stream='ontology' and kind in ('lift','pursuit') and seq < ? and seq > ? - 80",
                       (r[0], r[0])).fetchone()[0]
        return (a or r[0]) - 1, r[1] + 8
    turns = [(s, json.loads(d).get('turn')) for s, d in db.execute("select seq, data from events where stream='dialog' and kind='turn' order by seq")]
    if not turns:
        sys.exit('no turn of her voice in this log')
    i = len(turns) - 1 if turn == 'last' else next((j for j, t in enumerate(turns) if str(t[1]) == str(turn)), None)
    if i is None:
        sys.exit('no turn %s' % turn)
    a = turns[i][0] - 6
    nxt = turns[i + 1][0] - 7 if i + 1 < len(turns) else db.execute('select max(seq) from events').fetchone()[0]
    made = [k for (k,) in db.execute("select key from events where stream='task' and kind='created' and seq between ? and ?", (a, nxt))]
    b = nxt
    for k in made:
        b = max(b, (db.execute("select max(seq) from events where stream='task' and key=?", (k,)).fetchone()[0] or 0) + 8)
    return a, b


def chain(db, a, b, model=False):
    es = [e for e in rows(db, a, b)]
    t0 = es[0]['at'] if es else 0
    by = collections.defaultdict(list)
    for e in es:
        st = stage_of(e)
        if st:
            by[st].append(e)
    print('chain: seq %d..%d, %.1f s' % (a, b, (es[-1]['at'] - t0) if es else 0))
    for st in STAGES:
        mark = 'seen' if by[st] else '-'
        print('\n%-8s %s (%d)' % (st, mark, len(by[st])))
        for e in by[st]:
            print('  %6d %+7.1fs  %s' % (e['seq'], e['at'] - t0, line(e)))
            if model and e['stream'] == 'task' and e['kind'] == 'turn':
                for p in (e['d'].get('sent') or {}).get('pre') or []:
                    print('                   put before: %s' % clip(p, 400))
                if e['d'].get('thinking'):
                    print('                   thinking: %s' % clip(e['d']['thinking'], 400))
    return {st: len(by[st]) for st in STAGES}


def funnel(db, a=None, b=None):
    """→ the loop's counts over a log (or a range of it)."""
    c = collections.Counter()
    verdicts, gains, models, said, lifts, refused = (collections.Counter() for _ in range(6))
    ms, tin, tout, chars, msgs = [], [], [], [], []
    for e in rows(db, a, b):
        s, k, d = e['stream'], e['kind'], e['d']
        if s == 'dialog' and k == 'turn':
            c['voice turns'] += 1
        elif s == 'dialog' and k == 'tool':
            c['voice tool calls'] += 1
            if d.get('name') == 'consider':
                c['voice consider calls'] += 1
        elif s == 'dialog' and k == 'reply_done':
            c['voice replies'] += 1
        elif s == 'ontology':
            c['ontology ' + k] += 1
            if k == 'lift':
                lifts[d.get('what') or ('question' if d.get('atoms') else '?')] += 1
            elif k == 'round':
                verdicts[d.get('verdict') or '?'] += 1
                gains[d.get('gain') or 'none'] += 1
                said[d.get('said') or ''] += 1
            elif k == 'gate' and d.get('what') == 'refused':
                refused[d.get('why') or '?'] += 1
        elif s == 'task':
            c['task ' + k] += 1
            if k == 'turn':
                models[d.get('model') or '?'] += 1
                if d.get('error'):
                    c['task requests failed'] += 1
                else:
                    u, sent = d.get('usage') or {}, d.get('sent') or {}
                    ms.append(d.get('ms') or 0)
                    tin.append(u.get('in') or 0)
                    tout.append(u.get('out') or 0)
                    chars.append(sent.get('chars') or 0)
                    msgs.append(sent.get('messages') or 0)
            elif k == 'steered' and d.get('by') == 'rules':
                c['model steered by her rules'] += 1
        elif s == 'gate' and k == 'claim':
            c['gate claims by ' + str(d.get('by'))] += 1
        elif s == 'reasoning' and k == 'result':
            c['rules results ' + str(d.get('status'))] += 1

    def mid(xs):
        xs = sorted(xs)
        return xs[len(xs) // 2] if xs else 0
    out = {'counts': dict(sorted(c.items())), 'lifts by what': dict(lifts), 'round verdicts': dict(verdicts), 'round gains': dict(gains),
           'verdict sentences': dict(said.most_common(12)), 'her rules refused her task (why)': dict(refused.most_common(8)),
           'task requests by model': dict(models),
           'task request (median)': {'ms': mid(ms), 'tokens in': mid(tin), 'tokens out': mid(tout), 'chars sent': mid(chars), 'messages': mid(msgs)}}
    return out


def show(out):
    for k, v in out.items():
        print('\n' + k)
        for kk, vv in (v.items() if isinstance(v, dict) else [('', v)]):
            print('  %-44s %s' % (kk, vv))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('db')
    ap.add_argument('--turn')
    ap.add_argument('--task')
    ap.add_argument('--seq')
    ap.add_argument('--chain', action='store_true')
    ap.add_argument('--model', action='store_true')
    ap.add_argument('--json')
    x = ap.parse_args()
    db = sqlite3.connect('file:%s?mode=ro' % x.db, uri=True)
    a = b = None
    if x.seq:
        a, b = (int(v) for v in x.seq.split(':'))
    if x.turn or x.task:
        a, b = window(db, x.turn, x.task)
    if x.turn or x.task or x.chain:
        chain(db, a, b, x.model)
        return
    out = funnel(db, a, b)
    show(out)
    if x.json:
        json.dump(out, open(x.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
