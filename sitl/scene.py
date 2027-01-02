#!/usr/bin/env python3
"""A scene of a story played against a composition's own director, one question after another, as her host asks them.

    $METIS_PY sitl/scene.py SCENE.yaml ...          each scene on three seeds; exit 1 on a miss
    $METIS_PY sitl/scene.py --show SCENE.yaml       with what fired and what is kept after each beat

The home's scenes (sitl/run.sh) drive a whole house: devices, rooms, people. A cabin has no such world yet, and what a
scene of a car asks of her rules is one thing: told this now, and that a moment later, what does she conclude and what
does she still know? So a scene is a list of beats. This plays the part of her host (nina-core core/keep.go, the
runtime's keeps.go), and nothing else:

  - a beat is a question: what is told (`tells`: edges, once; `stands`: readings, told again with every beat until
    `ends` takes them away) goes to the director with what it kept, and it runs until it is quiet;
  - while it concludes step_wanted, it is given next_step at once, a question of its own, at most four times;
  - afterwards only what the director's keeps.yaml names is kept. Everything else is wiped.

A beat may put a request to a plugin of the car, its rules attached to the director as her host attaches them
(carbench/plugins.py, Link): `asks: {plugin, verb, class, by, reads}` (class: that of the thing that was called, for a
verb over things of several kinds; reads: what the plugin reads at that moment, a set of its host.yaml), and `became`
says how it ended: done or refused by the plugin's rules, held, doubted, turned_away or persons_only by hers. A scene
whose plugin is not here is NOT RUN, which is not a pass (--strict: a failure).

A beat with 'member' asks that specialist's own rules instead. Its run state is separate from the director's.
The scene names the state predicates to carry under members, and supplies the host's edges and initial slots.

What a scene checks, beat by beat: `expect` (concluded in this beat, or kept after it), `never` (neither). An entry is
an atom or a predicate's name. `never` over a whole scene stands beside `beats`. The words of the people are in `says`,
for the reader: no model is asked (level 1).
"""
import argparse
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ontology'))
os.environ.setdefault('METIS_HOME', str(ROOT))
STEP_CAP = 4
NAME = re.compile(r"[a-z_]\w*")
SEEDS = (1, 2, 3)
FIELDS = {'member', 'says', 'tells', 'stands', 'ends', 'expect', 'never', 'asks', 'became'}
sys.path.insert(0, str(ROOT / 'carbench'))


class NotHere(Exception):
    """The plugin a scene asks is not among the checkouts."""


def pred(atom):
    return atom.split('(')[0]


def tidy(atoms):
    return [str(a).replace(' ', '') for a in atoms or []]


def holds(entry, atoms):
    """An atom as written, or any atom of the predicate when only its name is given."""
    return entry in atoms if '(' in entry else any(pred(a) == entry for a in atoms)


class Host:
    """The director's host: its readings, its questions, and what is kept between them."""

    def __init__(self, director, keeps, seed, *, member=False):
        self.trigger = Counter() if member else Counter(["act"])
        import weights
        self.sample, self.director, self.keeps, self.seed = weights.sample, director, frozenset(keeps), seed
        self.kept, self.readings, self.n = Counter(), [], 0

    def question(self, atoms):
        self.n += 1
        before = self.kept + Counter(atoms)
        fired, after = self.sample(self.director, before + self.trigger, seed=self.seed * 1000 + self.n)
        after = Counter({a: n for a, n in after.items() if n > 0 and a != 'act'})
        self.kept = Counter({a: n for a, n in after.items() if pred(a) in self.keeps})
        return fired, set(after - before) | {a for a in self.kept}

    def beat(self, b):
        ends = tidy(b.get('ends'))
        missing = [a for a in ends if a not in self.readings]
        if missing:
            raise ValueError(f'ends what does not stand: {missing}')
        self.readings = [a for a in self.readings if a not in ends] + tidy(b.get('stands'))
        self.became, told = None, self.readings + tidy(b.get('tells'))
        if b.get('asks'):
            import plugins
            a, package = b['asks'], plugins.package(b['asks']['plugin'])
            if package is None:
                raise NotHere(a['plugin'])
            if tidy(a.get('reads')) not in [tidy(s) for s in package.sets(a['verb'])]:
                raise ValueError(f"{a['plugin']} has no such readings for {a['verb']}: {a.get('reads')}")
            self.became, fired, out = plugins.Link(self, self.seed).ask(a['plugin'], a['verb'], a['by'], tidy(a.get('reads')), told, a.get('class'))
        else:
            fired, out = self.question(told)
        for _ in range(STEP_CAP):
            if 'step_wanted' not in out:
                break
            f, more = self.question(['next_step'])
            fired, out = fired + f, (out - {'step_wanted'}) | more
        # what a later step took away again is not concluded: only what a person or her host would still find
        return fired, {a for a in out if pred(a) not in self.keeps or a in self.kept}


@lru_cache(maxsize=None)
def known(director):
    """The predicates the director's program has: a scene that names another is a mistake in the scene, and a `never`
    of a misspelt name would pass for ever."""
    import weights
    program, _ = weights._program(Path(director).resolve())
    return {n for e in list(program.events()) + list(program.links) for n in NAME.findall(repr(e))}


def named(scene):
    beats = scene['beats'] + [scene]
    return {pred(a) for b in beats for f in ('tells', 'stands', 'ends', 'expect', 'never') for a in tidy(b.get(f))}


def play(path, seed, show=False, keeps=None):
    path = Path(path).resolve()
    scene = yaml.safe_load(path.read_text())
    folder = (path.parent / scene['director']).resolve()
    keeps = yaml.safe_load(Path(keeps or folder / 'keeps.yaml').read_text())['keeps'] or []
    members = {}
    for name, carry in scene.get('members', {}).items():
        if not NAME.fullmatch(name):
            raise ValueError(f'bad member name: {name}')
        program = folder.parent / name / (name + '.llp')
        if set(carry) - known(program):
            raise ValueError(f'unknown state to carry in {name}: {carry}')
        members[name] = Host(program, carry, seed, member=True)
    strange = named(scene) - known(folder / 'director.llp')
    for member in members.values():
        strange -= known(member.director)
    if strange:
        raise ValueError(f'no such predicate in the director: {sorted(strange)}')
    host, faults, lines = Host(folder / 'director.llp', keeps, seed), [], []
    for i, b in enumerate(scene['beats'], 1):
        if set(b) - FIELDS:
            raise ValueError(f'{path.name} beat {i}: unknown {sorted(set(b) - FIELDS)}')
        target = members[b['member']] if 'member' in b else host
        if members:
            unknown = named({'beats': [b]}) - known(target.director)
            if unknown:
                raise ValueError(f'{path.name} beat {i}: unknown in {target.director.name}: {sorted(unknown)}')
        if target is not host and b.get('asks'):
            raise ValueError('only the director can ask a plugin')
        fired, out = target.beat(b)
        where = f'beat {i}' + (f' ("{b["says"]}")' if b.get('says') else '')
        if b.get('became') != target.became:
            faults.append(f"{where}: the plugin's deed became {target.became}, not {b.get('became')}")
        for e in tidy(b.get('expect')):
            if not holds(e, out):
                near = sorted(a for a in out if pred(a) == pred(e))
                faults.append(f'{where}: no {e}' + (f'; there is {near}' if near else ''))
        for e in tidy(b.get('never')) + tidy(scene.get('never')):
            if holds(e, out):
                faults.append(f'{where}: {sorted(a for a in out if a == e or pred(a) == e)} should not be')
        if show:
            lines += [f'  {where}', '    fired     ' + ' '.join(fired), '    concluded ' + ' '.join(sorted(out)),
                      '    kept      ' + ' '.join(sorted(target.kept))]
    return faults, lines


def job(args):
    path, seed, show, keeps = args
    try:
        return play(path, seed, show, keeps)
    except NotHere as e:
        return None, [str(e)]
    except Exception as e:                                       # a scene that cannot be played is a failure of it
        return [f'{type(e).__name__}: {e}'], []


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('scenes', nargs='+')
    ap.add_argument('--show', action='store_true')
    ap.add_argument('--keeps', help='another list of kept names, to see which scenes rest on the list')
    ap.add_argument('--jobs', type=int, default=6)
    ap.add_argument('--strict', action='store_true', help='a scene whose plugin is not here is a failure')
    a = ap.parse_args()
    start, seeds = time.time(), SEEDS[:1] if a.show else SEEDS
    todo = [(p, s, a.show, a.keeps) for p in a.scenes for s in seeds]
    with ProcessPoolExecutor(min(a.jobs, len(todo))) as pool:
        got = list(pool.map(job, todo))
    bad = absent = 0
    for p in a.scenes:
        mine = [(s, g) for (q, s, *_), g in zip(todo, got) if q == p]
        if mine[0][1][0] is None:
            absent += 1
            print(f'  NOT RUN  {Path(p).stem}: the plugin {mine[0][1][1][0]} is not here')
            continue
        failed = [(s, f) for s, (f, _) in mine if f]
        bad += bool(failed)
        print(f"  {'FAIL' if failed else 'pass'}  {Path(p).stem}")
        for s, f in failed:
            print('\n'.join(f'        seed {s}, {x}' for x in f))
        for _, (_, lines) in mine:
            if lines:
                print('\n'.join(lines))
    print(f'\n{len(a.scenes)} scenes, {len(seeds)} seeds each: ' + (f'{bad} FAIL' if bad else 'ALL PASS') + (f', {absent} NOT RUN' if absent else '') + f' ({time.time() - start:.0f} s)')
    return 1 if bad or (a.strict and absent) or absent == len(a.scenes) else 0


if __name__ == '__main__':
    sys.exit(main())
