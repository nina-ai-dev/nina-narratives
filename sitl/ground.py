#!/usr/bin/env python3
"""How many ground instances each rule of a built image has, and a limit on it.

    python3 sitl/ground.py BUILD_DIR [--limit N] [--top K]

A rule whose premises name two things nothing joins grounds to every pair of them (the maintainer, 2026-12-14:
"always avoid Cartesian expansion in the rules"). attention's `contend` named what is drawn and what is before them
in one rule: 415 x 415 = 172,225 of her director's 212,327 instances, 94 MB of image and most of her start on a
small device, and nothing failed. This reads every member's sidecar.json under BUILD_DIR (an image `metisc build`
wrote), prints each member's largest rules, and exits 1 when one rule has more instances than the limit (default
10,000: her largest honest rule has 4,482, pursuit's `explained`, over every class and sphere a cause may have).
The remedy is in the rule: one step for each thing, joined by a token (attention.llp, contend and defend).
"""
import collections, glob, os, re, sys

args = sys.argv[1:]
def opt(name, default):
    if name not in args:
        return default
    i = args.index(name)
    value = int(args[i + 1])
    del args[i:i + 2]
    return value


limit, top = opt('--limit', 10000), opt('--top', 3)
if len(args) != 1:
    sys.exit(__doc__)
RULE = re.compile(rb'"rule":\s*"([^"]+)"')
over = 0
sidecars = sorted(glob.glob(os.path.join(args[0], '**', 'members', '*', 'sidecar.json'), recursive=True))
if not sidecars:
    sys.exit(f'{args[0]}: no built member (members/*/sidecar.json)')
for path in sidecars:
    counts = collections.Counter(m.decode() for m in RULE.findall(open(path, 'rb').read()))
    member = os.path.basename(os.path.dirname(path))
    worst = counts.most_common(top)
    bad = [(r, n) for r, n in counts.items() if n > limit]
    over += len(bad)
    if bad or member == 'director':
        print(f"ground  {member}: {sum(counts.values())} instances of {len(counts)} rules; largest "
              + ', '.join(f'{r} {n}' for r, n in worst))
    for r, n in sorted(bad, key=lambda x: -x[1]):
        print(f"ground  TOO MANY  {member}: rule {r} has {n} ground instances (limit {limit}): its premises name things nothing joins")
sys.exit(1 if over else 0)
