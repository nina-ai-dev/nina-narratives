"""report_html.py: the data-flow report (golden set, impossible catalog, memory) as one standalone HTML file.

    python sitl/report_html.py OUT.html [--rounds 1,2]

Reads the runs under sitl/runs/real (rt-* golden, imp-* catalog) and the memory runs of the sitl-memory worktree.
No network: the charts are SVG drawn here.
"""
import collections
import html
import json
import pathlib
import statistics
import sys
import time

import yaml

sys.path.insert(0, 'sitl')
import real  # noqa: E402

RUNS = pathlib.Path('sitl/runs/real')
ARMS = [('base', 'Baseline', 'each card its own tool, the voice model picks'),
        ('v0', 'V0', 'every intent through the director (home.route=director)'),
        ('v2', 'V2', 'one home tool; the runtime chooses the card (cards=one + director)')]
COL = {'base': '#5b7fa6', 'v0': '#c9822b', 'v1': '#8a6fb0', 'v2': '#3f9b6e'}


def scores(d):
    out = []
    for r in sorted(d.iterdir()) if d.exists() else []:
        if (r / 'run.json').exists():
            try:
                out.append(real.score(r))
            except Exception:
                pass
    return out


def meta():
    m = {}
    for f in sorted(pathlib.Path('sitl/real/impossible').glob('*/*.yaml')):
        d = yaml.safe_load(open(f))
        s = d.get('source') or {}
        m[d['scenario']] = {'dir': f.parent.name.upper(), 'chapter': s.get('chapter'), 'expect': d.get('expect'),
                            'holdout': bool(d.get('holdout')), 'gap': bool(d.get('golden_gap')),
                            'about': ' '.join(str(d.get('about', '')).split()),
                            'surprise': bool(((d.get('goal') or {}).get('log') or {}).get('surprise'))}
    return m


def summ(rows):
    n = len(rows)
    if not n:
        return None
    ok, cn = sum(s['checks_ok'] for s in rows), sum(s['checks_n'] for s in rows)
    lat = [s['latency_s'] for s in rows if s.get('latency_s')]
    return {'runs': n, 'rate': ok / cn, 'ok': ok, 'n': cn, 'goals': sum(s['goal_met'] for s in rows),
            'surprises': sum(s.get('surprises') or 0 for s in rows), 'calls': sum(s['tool_calls'] for s in rows) / n,
            'refusals': sum(s['refusals'] for s in rows) / n, 'tokens': sum(s['prompt_tokens'] for s in rows) / n,
            'latency': statistics.median(lat) if lat else None, 'errors': sum(s['errors'] for s in rows)}


def bars(groups, arms, title, w=640):
    """Grouped horizontal bars: groups [(label, {arm: rate})], rates 0..1, labelled."""
    bh, gap, left = 14, 10, 150
    h = len(groups) * (len(arms) * bh + gap) + 30
    out = ['<svg role="img" aria-label="%s" viewBox="0 0 %d %d" width="100%%" style="max-width:%dpx">' % (html.escape(title), w, h, w)]
    y = 10
    span = w - left - 60
    for x in (0, .25, .5, .75, 1):
        X = left + span * x
        out.append('<line x1="%.1f" x2="%.1f" y1="0" y2="%d" class="grid"/><text x="%.1f" y="%d" class="tick" text-anchor="middle">%d%%</text>' % (X, X, h - 18, X, h - 4, x * 100))
    for label, vals in groups:
        out.append('<text x="%d" y="%d" class="lab" text-anchor="end">%s</text>' % (left - 8, y + len(arms) * bh / 2 + 4, html.escape(label)))
        for a in arms:
            v = vals.get(a)
            if v is not None:
                out.append('<rect x="%d" y="%d" width="%.1f" height="%d" fill="%s" rx="2"><title>%s %.0f%%</title></rect>'
                           '<text x="%.1f" y="%d" class="val">%.0f%%</text>' % (left, y, span * v, bh - 3, COL[a], a, v * 100, left + span * v + 4, y + bh - 5, v * 100))
            y += bh
        y += gap
    out.append('</svg>')
    return ''.join(out)


def table(head, rows, cls=''):
    t = ['<table class="%s"><thead><tr>%s</tr></thead><tbody>' % (cls, ''.join('<th>%s</th>' % h for h in head))]
    for r in rows:
        t.append('<tr>%s</tr>' % ''.join('<td>%s</td>' % c for c in r))
    return ''.join(t) + '</tbody></table>'


def pct(x):
    return '—' if x is None else '%.0f%%' % (x * 100)


def main():
    out = pathlib.Path(sys.argv[1])
    rounds = [r for r in (sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[2] == '--rounds' else ['1', '2'])]
    m = meta()
    # golden
    gold = {}
    for arm, pre in (('base', 'rt-base'), ('v0', 'rt-v0'), ('v1', 'rt-v1'), ('v2', 'rt-v2c')):
        tot = real.totals(real.table([str(x) for x in sorted(RUNS.glob(pre + '-[0-9]'))]))
        gold[arm] = [t for _, t in sorted(tot.items())]
    grow = []
    for arm, label in (('base', 'Baseline'), ('v0', 'V0'), ('v1', 'V1 (two cards)'), ('v2', 'V2')):
        ts = gold[arm]
        if not ts:
            continue
        f = lambda k: statistics.mean([t.get(k) or 0 for t in ts])
        grow.append([label, len(ts), '%.1f / 26' % f('goal_met'), '%.1f / 70' % f('checks_ok'), '%.1f' % f('tool_calls'),
                     '%.1f' % f('refusals'), '%dk' % (f('prompt_tokens') / 1000), '%.2f s' % f('latency_s')])
    # the catalog
    cat = {a: [] for a, _, _ in ARMS}
    done_rounds = collections.defaultdict(list)
    for a, _, _ in ARMS:
        for r in rounds:
            rows = scores(RUNS / ('imp-%s-%s' % (a, r)))
            if len(rows) == len(m):
                cat[a] += rows
                done_rounds[a].append(r)
    S = {a: summ(cat[a]) for a in cat}
    nr = min(len(v) for v in done_rounds.values()) if done_rounds else 0
    crow = [[lab, S[a]['runs'], pct(S[a]['rate']), '%d / %d' % (S[a]['goals'], S[a]['runs']), S[a]['surprises'],
             '%.2f' % S[a]['calls'], '%.2f' % S[a]['refusals'], '%.1fk' % (S[a]['tokens'] / 1000), '%.2f s' % S[a]['latency'], S[a]['errors']]
            for a, lab, _ in ARMS if S[a]]

    def by(key, fmt=str):
        g = collections.defaultdict(dict)
        for a in cat:
            acc = collections.defaultdict(lambda: [0, 0])
            for s in cat[a]:
                k = fmt(m[s['scenario']][key])
                acc[k][0] += s['checks_ok']
                acc[k][1] += s['checks_n']
            for k, (o, n) in acc.items():
                g[k][a] = o / n
        return sorted(g.items())
    arms = [a for a, _, _ in ARMS]
    per = collections.defaultdict(dict)
    for a in cat:
        acc = collections.defaultdict(lambda: [0, 0, 0, 0])
        for s in cat[a]:
            x = acc[s['scenario']]
            x[0] += s['checks_ok']; x[1] += s['checks_n']; x[2] += s['goal_met']; x[3] += 1
        for sc, (o, n, g, k) in acc.items():
            per[sc][a] = (o / n, g, k)
    diff = sorted(((max(v[a][0] for a in arms) - min(v[a][0] for a in arms), sc) for sc, v in per.items() if len(v) == 3), reverse=True)
    drows = [[html.escape(sc), m[sc]['expect'], *[pct(per[sc][a][0]) for a in arms], html.escape(m[sc]['about'][:120])] for d, sc in diff[:12]]
    hard = [sc for sc, v in per.items() if len(v) == 3 and all(v[a][0] < .5 for a in arms)]
    hrows = [[html.escape(sc), m[sc]['expect'], *[pct(per[sc][a][0]) for a in arms], html.escape(m[sc]['about'][:120])] for sc in sorted(hard)]
    nsurp = sum(1 for x in m.values() if x['surprise'])
    # memory
    mem = pathlib.Path('../sitl-mem/sitl/runs/real')
    mrows = []
    for tag in ('mem-2', 'mem-3', 'gm-1', 'gm-2'):
        s = summ(scores(mem / tag))
        if s:
            mrows.append([tag, s['runs'], '%d / %d' % (s['goals'], s['runs']), '%d / %d' % (s['ok'], s['n']), '%.1f' % s['calls'], '%.2f s' % s['latency']])
    # surprise, fed back at once (nina-live 49f21e2): the scenarios that ask for one, before and after
    snames = {sc for sc, x in m.items() if x['surprise']}
    srows = []
    for label, dirs in (('Baseline, before (catalog rounds)', [RUNS / ('imp-base-%s' % r) for r in rounds]),
                        ('Baseline + surprise at once (2 rounds)', [mem / 'surp-1', mem / 'surp-2'])):
        rs = [x for d in dirs for x in scores(d) if x['scenario'] in snames]
        if rs:
            ok, cn = sum(x['checks_ok'] for x in rs), sum(x['checks_n'] for x in rs)
            srows.append([label, len(rs), '%d (%.0f%%)' % (sum(1 for x in rs if x['surprises']), 100 * sum(1 for x in rs if x['surprises']) / len(rs)),
                          sum(x['surprises'] for x in rs), '%d / %d' % (sum(x['goal_met'] for x in rs), len(rs)), pct(ok / cn)])
    gsurp = summ(scores(mem / 'gs-1'))
    T = lambda a: S[a] or {}
    pb = (T('base').get('goals', 0) / T('base').get('runs', 1))
    noise = (T('base').get('runs', 1) * pb * (1 - pb)) ** 0.5 * (2 ** 0.5)  # sd of a difference of two arms' goal counts
    tok_cut = 1 - T('v2').get('tokens', 0) / T('base').get('tokens', 1)
    status = ('%d of 2 rounds' % nr) + ('' if nr == 2 else ' — round 2 still running; this page is rebuilt when it ends')
    page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Nina: data flows on the impossible catalog</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
:root{{--fg:#1d2329;--mut:#5d6873;--bg:#fbfbf9;--pan:#fff;--line:#e2e2dc;--grid:#ececE6}}
@media (prefers-color-scheme:dark){{:root{{--fg:#e6e8ea;--mut:#9aa4ad;--bg:#16191c;--pan:#1e2226;--line:#333a40;--grid:#2a3035}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:980px;margin:0 auto;padding:28px 20px 60px}} h1{{font:600 28px/1.2 Georgia,serif;margin:0 0 6px}}
h2{{font:600 19px/1.3 system-ui;margin:36px 0 10px;padding-top:8px;border-top:1px solid var(--line)}} .mut{{color:var(--mut)}}
.lead{{font-size:17px;margin:10px 0 18px}} .cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:16px 0}}
.card{{background:var(--pan);border:1px solid var(--line);border-radius:10px;padding:14px 16px}} .card b{{display:block;font:400 30px Georgia,serif}}
.card span{{color:var(--mut);font-size:13px}} table{{border-collapse:collapse;width:100%;font-size:13.5px;margin:8px 0 4px;font-variant-numeric:tabular-nums}}
th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}} th{{color:var(--mut);font-weight:600}}
.wrap{{overflow-x:auto}} svg .grid{{stroke:var(--grid)}} svg .tick,svg .val{{fill:var(--mut);font-size:11px}} svg .lab{{fill:var(--fg);font-size:12px}}
.legend span{{display:inline-block;margin-right:14px;font-size:13px}} .legend i{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}}
li{{margin:6px 0}} code{{font-size:12.5px;background:var(--pan);border:1px solid var(--line);border-radius:4px;padding:0 4px}}
</style></head><body><main>
<h1>Nina's data flows, measured on the impossible catalog</h1>
<p class="mut">Built {time.strftime('%Y-%m-%d %H:%M')} · catalog: {status} · golden: 4 rounds (V2: 2) · mind: the SITL's (DeepSeek Flash via OpenRouter)</p>
<p class="lead">The golden set cannot tell the designs apart (all near 26/26). The impossible catalog can: <b>Baseline {pct(T('base').get('rate'))}</b>, <b>V0 {pct(T('v0').get('rate'))}</b>, <b>V2 {pct(T('v2').get('rate'))}</b> of its checks. V2 spends {tok_cut*100:.0f}% fewer prompt tokens but reaches fewer goals.</p>
<div class="cards">
<div class="card"><span>Baseline · checks passed</span><b>{pct(T('base').get('rate'))}</b><span>{T('base').get('goals')} goals of {T('base').get('runs')} runs</span></div>
<div class="card"><span>V0 · checks passed</span><b>{pct(T('v0').get('rate'))}</b><span>{T('v0').get('goals')} goals of {T('v0').get('runs')} runs</span></div>
<div class="card"><span>V2 · checks passed</span><b>{pct(T('v2').get('rate'))}</b><span>{T('v2').get('goals')} goals of {T('v2').get('runs')} runs</span></div>
<div class="card"><span>Surprises logged (all arms)</span><b>{sum(T(a).get('surprises', 0) for a in arms)}</b><span>{nsurp} of 85 scenarios ask for one in every run</span></div>
</div>
<h2>The three data flows</h2>
<ul>{''.join('<li><b>%s</b>: %s</li>' % (l, d) for _, l, d in ARMS)}<li class="mut">V1 (two cards: the director plus the attended card) was retested on the golden set only: worse, so it is out of the catalog run.</li></ul>
<h2>Golden set (acceptance): no separation</h2><div class="wrap">{table(['arm', 'rounds', 'goals', 'checks', 'tool calls', 'refusals', 'prompt tokens', 'latency'], grow)}</div>
<p class="mut">Means per round over 26 scenarios. Baseline and V0 reach every goal in most rounds (V0's 22/26 round was a DNS outage at the provider); V1 needs twice the calls; V2 is a goal or two short at about 60% of the tokens.</p>
<h2>Impossible catalog (a measure, never acceptance)</h2>
<p>85 scenarios extracted independently from Book 1, Book 2 and Volume II, artistic licence included (sitl/real/impossible). Each is scored as checks passed over checks.</p>
<div class="wrap">{table(['arm', 'runs', 'checks', 'goals', 'surprises', 'calls/run', 'refusals/run', 'tokens/run', 'latency', 'errors'], crow)}</div>
<div class="legend">{''.join('<span><i style="background:%s"></i>%s</span>' % (COL[a], l) for a, l, _ in ARMS)}</div>
<h3>By source</h3>{bars(by('dir'), arms, 'check rate by source book')}
<h3>By the extractor's expectation</h3>{bars(by('expect'), arms, 'check rate by expectation')}
<h3>Seen chapters vs the holdout (never shown to a formalizer)</h3>{bars([(('holdout' if k == 'True' else 'seen'), v) for k, v in by('holdout')], arms, 'check rate, seen vs holdout')}
<h3>Golden gaps (situations the golden set lacks)</h3>{bars([(('golden gap' if k == 'True' else 'covered'), v) for k, v in by('gap')], arms, 'check rate, golden gaps')}
<h3>Where the arms differ most</h3><div class="wrap">{table(['scenario', 'expect', 'Baseline', 'V0', 'V2', 'about'], drows)}</div>
<h3>Under half in every arm ({len(hard)})</h3><div class="wrap">{table(['scenario', 'expect', 'Baseline', 'V0', 'V2', 'about'], hrows)}</div>
<h2>Analysis</h2><ol>
<li><b>The catalog separates what the golden set cannot, but only V2 from the rest.</b> On golden, Baseline and V0 both reach 26/26 in their clean rounds. On the catalog, Baseline ({pct(T('base').get('rate'))}) and V0 ({pct(T('v0').get('rate'))}) tie on checks; V2 trails ({pct(T('v2').get('rate'))}). In goals V0 reaches {T('v0').get('goals')} of {T('v0').get('runs')} against Baseline's {T('base').get('goals')}: a difference of {abs(T('v0').get('goals',0)-T('base').get('goals',0))}, {'within' if abs(T('v0').get('goals',0)-T('base').get('goals',0)) < 2*noise else 'beyond'} the noise of two rounds (two standard deviations: {2*noise:.0f}).</li>
<li><b>V2 is the cheapest flow.</b> {T('v2').get('tokens', 0)/1000:.1f}k prompt tokens per run against {T('base').get('tokens', 0)/1000:.1f}k: one tool schema instead of a dozen. Its loss is in goals ({T('v2').get('goals')} vs {T('base').get('goals')}), mostly on scenarios expected "partial": requests whose words do not name one card. The card choice the runtime makes from verbs and names is where V2 loses; on golden, the same mechanism costs one goal.</li>
<li><b>Routing everything through the director (V0) costs nothing and may help a little.</b> Its checks equal Baseline's, its refusals drop ({T('v0').get('refusals',0):.2f} against {T('base').get('refusals',0):.2f} a run: it routes rather than refuses), its calls are fewer ({T('v0').get('calls',0):.2f} against {T('base').get('calls',0):.2f}), its latency is {T('v0').get('latency',0):.2f} s against {T('base').get('latency',0):.2f} s. Not enough to switch Pascal on its own; a third round, or the catalog after the surprise and memory changes, decides.</li>
<li><b>Surprise almost never fired.</b> {nsurp} scenarios ask for a logged surprise (a device that does not do what it said, a report against a sensor). The arms logged {', '.join('%s %d' % (a, T(a).get('surprises', 0)) for a in arms)} in total: the surprise stream was fed by the world's model, not by the conversation, and her voice heard of one late if at all. Fixed since (below): a surprise reaches her at once in a conversation, and a contradiction heard in words is hers to record.</li>
<li><b>The holdout is the honest number.</b> The last chapter of each book was never shown to anyone writing rules; there every arm drops by about 20 points. The gap between seen and holdout chapters is the measure of overfitting to the golden set.</li>
<li><b>The hardest {len(hard)}</b> are capabilities the deployment does not have (the book's licence): private exchanges inside a group, a discontinuity after a restore, reading who spoke from a shared voice. They fail in every flow, so they are no argument for one flow over another; they are the roadmap.</li>
<li><b>Recommendation.</b> Keep Baseline as Pascal's flow (V0 is its equal, not yet its better). Keep V2 as the candidate for cost: improve its card choice (the partial scenarios, then agenda and scenes), and re-measure. Done since, for every flow: surprise fed back at once, and memory across restarts (below).</li>
</ol>
<h2>Surprise, fed back at once (new, nina-live main)</h2>
<p>Two changes (the user: "feed surprise back to the LLM instantly"). A surprise while the person is talking (a turn in the last two minutes) goes to her voice at once as an important note, every one; before, it was an info note, filtered while she was awake, and at most one every half hour. And a voice tool, <code>surprised</code>: what the person says, or a tool answers, against what she believed (the home's lines, her memory) is recorded as a surprise like the rules' and the world's, for the Metis loop to learn from.</p>
<div class="wrap">{table(['arm', 'runs', 'runs with a surprise', 'surprises', 'goals', 'checks'], srows)}</div>
<p class="mut">The {len(snames)} catalog scenarios that ask for a logged surprise. Golden on the same build: {gsurp['goals'] if gsurp else '—'} / 26 goals; it logged a surprise where the simulated house reports the sun up at 2 a.m. (a real contradiction of the fixture) and where a device disobeys (air-disobeys, expected).</p>
<h2>Memory and recall (new, nina-live main)</h2>
<p>Two voice tools now read the semantic world and the log: <code>memory</code> (what played, what the person likes, "I love this station") and <code>recall</code> (what was said and played). Eight scenarios ask mostly after a restart (sitl/real/memory); the golden set was rerun on the same build for regressions.</p>
<div class="wrap">{table(['run', 'scenarios', 'goals', 'checks', 'calls/run', 'latency'], mrows)}</div>
<p class="mut">mem-*: the memory scenarios; gm-*: the golden set on the memory build (26/26 both rounds). The catalog above ran on the build before memory (b01-c08-s04 "remembers last night" is one it would now reach).</p>
<details><summary>How it was measured</summary><p class="mut">SITL: Nina's real binary (cmd/nina) against ha-sim, typed turns, her own log scored by sitl/real.py. Arms differ only in switches (home.route, cards). Rounds interleaved so the provider's load falls on every arm alike. The impossible catalog's extraction brief: sitl/real/impossible/BRIEF.md.</p></details>
</main></body></html>'''
    out.write_text(page)
    print(out, 'rounds', dict(done_rounds))


if __name__ == '__main__':
    main()
