#!/usr/bin/env python3
"""The car's plugins on her director: two programs, each on its own, and this file as the link between them.

    $METIS_PY carbench/plugins.py              every package found; exit 1 when an answer differs from the record
    $METIS_PY carbench/plugins.py --update     record what they answer now (read the diff before committing it)

A plugin brings its rules as a Metis package (nina/rules: its program, its port on her ontology, host.yaml with every
set of readings its host can give it). For each package:
  1. its port compiles, is read by her ontology's own reader, and nothing is wrong with it (ontology/ports.py);
  2. each command, on each set of readings of host.yaml, ends in exactly one of done and refused, on every seed;
  3. each verb it offers is asked of the car's director by every role in a parked car, and what her rules let through is
     asked of the plugin's: the pair of answers is recorded in carbench/plugins/NAME.yaml (or --record DIR). A verb over
     things of several kinds is asked on each of their classes.

`Link` is what her host does with a deed (nina-core core/carry.go): ask the director; what goes is asked of the
plugin's rules on readings taken then; a person's deed that is done leaves its receipt (`called`), then its end (`done`).
sitl/scene.py plays a story's beats through it (`plugins`, `asks`, `became`).

Where packages are looked for: CAR_PLUGINS (folders, with `:`), else the checkouts beside this one (../ivx-*).
A private plugin runs this in its own repository; a package that is not there is said, never counted as passed.
"""
import argparse
import os
import shutil
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
for p in ('sitl', 'ontology', 'carbench'):
    sys.path.insert(0, str(ROOT / p))
os.environ.setdefault('METIS_HOME', str(ROOT))
SEEDS = (1, 2, 3)
PEOPLE = {'owner', 'member', 'guest'}
DIRECTOR = ROOT / 'workspaces/car/domains/director'


@lru_cache(maxsize=None)
def found():
    """{package: its folder}. A package is a folder nina/rules with a port.llp; its name is its program's."""
    roots = [Path(p) for p in os.environ.get('CAR_PLUGINS', '').split(':') if p] or sorted(ROOT.parent.glob('ivx-*'))
    out = {}
    for port in sorted({q for r in roots for g in ('port.llp', 'nina/rules/port.llp', 'plugins/*/nina/rules/port.llp') for q in r.glob(g)}):
        out.setdefault(Path(yaml.safe_load((port.parent / 'domain.yaml').read_text())['program']).stem, port.parent)
    return out


class Package:
    def __init__(self, name, folder):
        import ports
        self.name, self.wrong = name, []
        self.tmp = tempfile.TemporaryDirectory(prefix='carbench-')
        self.folder = Path(self.tmp.name) / name             # its own copy: nothing is written beside its sources
        shutil.copytree(folder, self.folder, ignore=shutil.ignore_patterns('build'))
        rows = ports.compiled(self.folder)
        if (self.folder / 'port.rows').exists() and (self.folder / 'port.rows').read_text() != rows:
            self.wrong.append('port.rows is not what port.llp compiles to')
        (self.folder / 'port.rows').write_text(rows)
        self.port = ports.read(self.folder)
        self.wrong += ports.check(self.port, self.folder)
        host = self.folder / 'host.yaml'
        verbs = ((yaml.safe_load(host.read_text()) or {}).get('readings') or {}).get('verbs') if host.exists() else None
        self.readings = {str(v): [[str(a) for a in s] for s in sets] for v, sets in (verbs or {}).items()}
        self.verbs = {**self.port['offers'], **self.port['own']}
        self.wrong += [f'host.yaml reads for {v}, which the port has not' for v in self.readings if v not in self.verbs]

    def classes(self, verb):
        """The classes of hers a verb is a deed on: one, or one for each kind of its things."""
        return [k for _, k in self.meanings(verb)]

    def meanings(self, verb):
        o = self.port['offers'][verb]
        return [tuple(x) for x in o.get('kinds') or [[o['deed'], o['class']]]]

    def deed(self, verb, on=None):
        """(deed, class) of a verb on a thing of the class `on`."""
        fit = [m for m in self.meanings(verb) if on in (None, m[1])]
        if len(fit) != 1:
            raise ValueError(f'{self.name}: {verb} on {on or "a thing of no class"}: it is a deed on {self.classes(verb)}')
        return fit[0]

    def sets(self, verb):
        return self.readings.get(verb) or [[]]

    def its_rules(self, verb, readings, seed):
        import weights
        cmd = self.verbs[verb]['cmd']
        _, after = weights.sample(self.folder / f'{self.name}.llp', Counter([f'cmd({cmd})', *readings]), seed=seed)
        ends = [e for e in ('done', 'refused') for _ in range(after.get(f'{e}({cmd})', 0))]
        return ends[0] if len(ends) == 1 else f'{len(ends)} ends'


@lru_cache(maxsize=None)
def package(name):
    return Package(name, found()[name]) if name in found() else None


class Link:
    """A person's request carried across the two programs. `host` is sitl/scene.py's (the director and what it keeps)."""

    def __init__(self, host, seed):
        self.host, self.seed = host, seed

    def ask(self, name, verb, by, reads=(), told=(), on=None):
        """→ (what became of it, fired, concluded). A deed her rules hold with nothing against it goes ahead (joint.py).
        on: the class of the thing that was called, which decides for a verb over things of several kinds (ontolink Kinds):
        none said, or one the verb has no deed for, is a mistake of whoever asks."""
        p = package(name)
        offer = p.port['offers'].get(verb)
        if offer is None:                                    # the plugin's own verb: it is no deed on a thing of hers
            fired, out = self.host.question(list(told))
            return p.its_rules(verb, reads, self.seed), fired, out
        if by == 'nina' and offer.get('hers') is False:       # a person's only: never asked as her idea (ontolink link.go)
            return 'persons_only', *self.host.question(list(told))
        at = '(%s,%s)' % p.deed(verb, on)
        fired, out = self.host.question(list(told) + ['asked' + at, f'asker({by})'])
        names = {a.split('(')[0] for a in out if a.endswith(at) or a.startswith('doubt')}
        if 'turned_away' in names:
            return 'turned_away', fired, out
        if 'go' not in names and not ('held' in names and 'weigh' in names and 'doubt' not in names):
            return ('doubted' if 'doubt' in names else 'held' if 'held' in names else 'nothing'), fired, out
        end = p.its_rules(verb, reads, self.seed)
        if end == 'done':
            for edge in (['called'] if by in PEOPLE else []) + ['done']:
                f, more = self.host.question([edge + at])
                fired, out = fired + f, out | more
        return end, fired, out


def one(job):
    """One question of a record, in a process of its own: what a verb's rules say, or what a role gets."""
    import scene
    name, verb, role, reads, seed, on = job
    if role is None:
        return package(name).its_rules(verb, reads, seed)
    keeps = yaml.safe_load((DIRECTOR / 'keeps.yaml').read_text())['keeps'] or []
    return Link(scene.Host(DIRECTOR / 'director.llp', keeps, seed), seed).ask(name, verb, role, reads, ['car(parked)'], on)[0]


def answers(name, pool):
    """The package's record: each verb's end on each set of readings, and what each role gets when nothing bars it."""
    from deeds import roles
    p = package(name)
    wrong, out, asked = list(p.wrong), {}, []
    for verb in p.verbs:
        row = out[verb] = {'rules': {}, 'asked by': {}}
        free = None
        for reads in p.sets(verb):
            ends = {p.its_rules(verb, reads, s) for s in SEEDS}
            row['rules'][' '.join(reads) or 'nothing'] = end = ends.pop() if len(ends) == 1 else 'by the seed'
            if end not in ('done', 'refused'):
                wrong.append(f'{verb} on {reads}: {end}')
            free = reads if free is None and end == 'done' else free
        if free is None:
            wrong.append(f'{verb} is never done')
        if verb not in p.port['offers']:
            del row['asked by']
            continue
        by = {k: {role: [pool.submit(one, (name, verb, role, free or [], s, k)) for s in SEEDS] for role in roles()} for k in p.classes(verb)}
        asked += by.values()
        row['asked by'] = by if len(by) > 1 else by[p.classes(verb)[0]]
    for row in asked:
        for role, seen in row.items():
            ends = {f.result() for f in seen}
            row[role] = ends.pop() if len(ends) == 1 else 'by the seed'
    return wrong, out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('names', nargs='*', help='packages (default: all found)')
    ap.add_argument('--update', action='store_true')
    ap.add_argument('--record', type=Path, default=ROOT / 'carbench/plugins')
    a = ap.parse_args()
    names, bad = a.names or sorted(found()), 0
    if not names:                                             # Nina Live's integration has none of them beside it
        print('  NOT RUN  no plugin of the car is beside this checkout')
        return 0
    pool = ProcessPoolExecutor(min(8, len(os.sched_getaffinity(0))))
    here = {n: answers(n, pool) for n in names if package(n)}
    for name in names:
        if not package(name):
            print(f'  NOT RUN  {name}: no such package here')
            bad += 1
            continue
        wrong, now = here[name]
        record = a.record / f'{name}.yaml'
        if a.update and not wrong:
            a.record.mkdir(parents=True, exist_ok=True)
            record.write_text(yaml.safe_dump(now, sort_keys=False, width=200))
        was = yaml.safe_load(record.read_text()) if record.exists() else None
        if was is None:
            wrong.append(f'nothing recorded in {a.record.name}/{record.name}')
        elif was != now:
            wrong += [f'{v}: {(was.get(v))} -> {now.get(v)}' for v in sorted(set(was) | set(now)) if was.get(v) != now.get(v)]
        for w in wrong:
            print(f'  FAIL  {name}: {w}')
        n = sum(len(r['rules']) + sum(len(x) if isinstance(x, dict) else 1 for x in r.get('asked by', {}).values()) for r in now.values())
        print(f'  {"FAIL" if wrong else "pass"}  {name}: {len(now)} verbs, {n} answers')
        bad += bool(wrong)
    absent = sorted(p.stem for p in a.record.glob('*.yaml') if p.stem not in found()) if not a.names else []
    for name in absent:
        print(f'  NOT RUN  {name}: recorded, and its package is not here')
    print(f'{len(names)} packages, {len(SEEDS)} seeds each: ' + (f'{bad + len(absent)} FAIL' if bad or absent else 'ALL PASS'))
    return 1 if bad or absent else 0


if __name__ == '__main__':
    sys.exit(main())
