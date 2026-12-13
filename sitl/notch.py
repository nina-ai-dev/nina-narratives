"""Notching her remedy choice from a household's acceptances: spec 19's surprise, then a reweighting overlay.

    source ~/.cache/nina-sitl/pinned/env.sh
    python3 sitl/notch.py [--episodes 30] [--prefer airing=0.8,cooling=0.2] [--delta 0.01]

The choice point is ontology/behavior/remedy's `choose_remedy`: for one cause, one of the options becomes her idea, weighted
by `w_remedy(deed, class)` (bound by ontology/weights.py: the base, or the overlay in NINA_NOTCH). The experiment runs
the real ontology in the metis shell (its sim world, with the plugin), on one situation: the evening is hot from the
cooking, it is cool outside; cooling (oppose) and airing (draw the outside in) are both ways.

1. base episodes: her proposal per seed, at the base weights. A simulated household has its own way of dealing with
   it (its hidden preference, drawn per episode, addressed by the episode so the draws never shift); her proposal is
   accepted when it is the household's way.
2. spec 19 (metis-lang/spec/19-proposal-probabilistic-surprise.md §3): at the site,
   S = log P(counts | Dirichlet(alpha)) - sum_x n_x log q_x, with q the site's current rates; S >= log(1/delta) is a
   probabilistic surprise: the household's ways are evidence against the weights.
3. the notch (metispy metis/kernel/notch.py's doctrine, applied to this one site): the Dirichlet posterior mean per
   candidate, alpha the base prior; shipped as an overlay in Metis's row format, never a catalog edit.
4. episodes with the overlay: the acceptance rate before and after, and the gate's answers unchanged (this weight only
   chooses among ways already allowed).

The household's preference is the SITL's truth, a test of direction only. Real weights come only from consented real
episodes (AGENTS.md: no empirical weights from fiction).
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / 'ontology/sim'
SITUATION = ['assert became(temperature,here,high)', 'assert at(cooking,here)',
             'assert level_is(temperature,outside,low)', 'assert part(evening)', 'run 60', 'state']


def propose(seed, overlay=None):
    """Her proposal for the situation at this seed: the set of propose(D,K) in the final state."""
    env = dict(os.environ)
    if overlay:
        env['NINA_NOTCH'] = str(overlay)
    else:
        env.pop('NINA_NOTCH', None)
    r = subprocess.run([os.environ.get('METIS_PY', 'python3'), '-m', 'metis.lang.repl', '--seed', str(seed), 'world.llp'],
                       input='\n'.join(SITUATION) + '\n', capture_output=True, text=True, cwd=SIM, env=env, timeout=300)
    got = sorted(set(re.findall(r'propose\((\w+),(\w+)\)', r.stdout)))
    return got


def household(prefer, episode):
    """The household's own way this episode: drawn from its hidden preference, addressed by the episode."""
    u = int(hashlib.sha256(('household:%d' % episode).encode()).hexdigest()[:12], 16) / float(1 << 48)
    acc = 0.0
    for way, p in prefer:
        acc += p
        if u < acc:
            return way
    return prefer[-1][0]


def lgamma(x):
    return math.lgamma(x)


def surprise(counts, rates, alpha):
    """spec 19 §3: S = log P(counts | Dirichlet(alpha)) - sum n_x log q_x (a sequence's probability, rates unknown)."""
    a0, n = sum(alpha.values()), sum(counts.values())
    log_marginal = lgamma(a0) - lgamma(a0 + n) + sum(lgamma(alpha[x] + counts.get(x, 0)) - lgamma(alpha[x]) for x in alpha)
    log_fixed = sum(c * math.log(rates[x]) for x, c in counts.items())
    return log_marginal - log_fixed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--episodes', type=int, default=30)
    ap.add_argument('--prefer', default='airing=0.8,cooling=0.2', help='the household truth: class=p, ...')
    ap.add_argument('--delta', type=float, default=0.01, help="spec 19's false-surprise rate")
    ap.add_argument('--out', default=str(ROOT / 'sitl/runs/notch'))
    ap.add_argument('--force', action='store_true', help='ship the overlay without a spec 19 surprise (a test only)')
    a = ap.parse_args()
    prefer = [(w.split('=')[0], float(w.split('=')[1])) for w in a.prefer.split(',')]
    ways = [w for w, _ in prefer]
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    def episodes(overlay):
        rows, accepted = [], 0
        for e in range(1, a.episodes + 1):
            got = propose(e, overlay)
            hers = got[0][1] if len(got) == 1 else None
            theirs = household(prefer, e)
            ok = hers == theirs
            accepted += ok
            rows.append({'episode': e, 'proposed': got, 'household': theirs, 'accepted': ok})
        return rows, accepted

    base_rows, base_ok = episodes(None)
    one = sum(len(r['proposed']) == 1 for r in base_rows)
    counts = {w: sum(r['household'] == w for r in base_rows) for w in ways}
    alpha = {w: 1.0 for w in ways}                    # the base prior: every way equally likely, the strength of one
    rates = {w: 1.0 / len(ways) for w in ways}         # the site's rates at the base weights (all 1.0)
    s = surprise(counts, rates, alpha)
    threshold = math.log(1 / a.delta)
    posterior = {w: (alpha[w] + counts[w]) / (sum(alpha.values()) + sum(counts.values())) for w in ways}
    overlay = {'rows': [{'port': 'w_remedy', 'args': ['begin', w], 'row': [], 'notched': round(posterior[w], 6)} for w in ways],
               'sheet': [{'args': ['begin', w], 'prior': rates[w], 'posterior': round(posterior[w], 4),
                          'evidence': counts[w]} for w in ways]}
    ov_path = out / 'w_remedy.overlay.json'
    ov_path.write_text(json.dumps(overlay, indent=1) + '\n')
    shipped = s >= threshold or a.force          # spec 19 §0: a reweighting is proposed only after a surprise
    notched_rows, notched_ok = episodes(ov_path) if shipped else ([], None)
    report = {
        'situation': SITUATION[:4], 'household_truth': dict(prefer), 'episodes': a.episodes,
        'one_proposal_per_episode': '%d/%d' % (one, a.episodes),
        'base': {'proposed': {w: sum(r['proposed'] == [('begin', w)] for r in base_rows) for w in ways},
                 'accepted': base_ok},
        'spec19': {'counts': counts, 'rates': rates, 'S': round(s, 3), 'log_1_over_delta': round(threshold, 3),
                   'surprise': s >= threshold},
        'overlay': str(ov_path.relative_to(ROOT)), 'shipped': shipped, 'forced': bool(a.force and s < threshold),
        'sheet': overlay['sheet'],
        'notched': {'proposed': {w: sum(r['proposed'] == [('begin', w)] for r in notched_rows) for w in ways},
                    'accepted': notched_ok} if shipped else 'not shipped: no surprise yet (more episodes, or --force)',
    }
    (out / 'report.json').write_text(json.dumps({**report, 'base_rows': base_rows, 'notched_rows': notched_rows}, indent=1) + '\n')
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
