#!/usr/bin/env python3
"""Narration in the loop, checked in the SITL (nina-live docs/design/narration-in-the-loop.md, subject s-102d2886).

Her host no longer says her rules' conclusions in sentences of its own, one template per predicate; it says the %%
sentence of each rule the question fired, bound from the rule's ground name. This check replays the ontology's
recorded traces (ontology/sim and each domain's sim/: the cases her rules are known to meet) through the same priced
sampler the SITL runs (weights.sample), and for every rule that fired:

  - every rule that leaves one of the predicates the host's templates used to say (cause, carried, foreseen,
    threatened, at_risk, doubt, alert, because, stands, overruled, unsure, next_up, wanted_for; the pursuit's
    verdicts) has a sentence, a `qui` rule too (metisc gave its events none before metis-lang sidecar/qui-lines);
  - its sentence binds whole: no {SLOT} left, and no class name with its underscores (a name is said in words);
  - what a beat left of those predicates can be said through its why-cone (some rule in the cone has a sentence).

No model is called: the narration is the rules' own, in the step that asked.

    sitl/narration_cases.py              every trace; a table of what each templated predicate was met by
    sitl/narration_cases.py composed     ontology/sim only (the composed traces)
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ONT = ROOT / 'ontology'
sys.path.insert(0, str(ONT))

TEMPLATED = ('cause', 'carried', 'foreseen', 'threatened', 'at_risk', 'doubt', 'alert', 'because', 'stands',
             'overruled', 'unsure', 'next_up', 'wanted_for', 'satisfied', 'given_up', 'awaits', 'go_on')
RULE = re.compile(r'^(?:qui\s+)?(\w+)\s*(?:\[[^\]]*\])?\s*:')
SLOT = re.compile(r'\{(\w+)\}')


def docs(root=ONT):
    """Each rule's %% sentence, by its name, as metisc's rule_lines reads it (a stage rule's and a qui rule's)."""
    out = {}
    for f in sorted(root.rglob('*.llp')):
        doc = []
        for raw in f.read_text().split('\n'):
            s = raw.strip()
            if s.startswith('%%'):
                doc.append(s[2:].strip())
                continue
            if s.startswith('%') or not s:
                continue
            m = RULE.match(s)
            if m and doc and m.group(1) not in ('stage', 'include', 'type', 'pred', 'weight', 'guard', 'input', 'output'):
                out.setdefault(m.group(1), ' '.join(doc))
            doc = []
    return out


def bindings(name):
    m = re.match(r'^[^\[]+\[(.*)\]$', name)
    if not m:
        return {}
    return dict(kv.split('=', 1) for kv in m.group(1).split(',') if '=' in kv)


def bind(doc, name):
    """The sentence with its slots filled from the ground name, each value in words (underscores to spaces)."""
    b = bindings(name)
    return SLOT.sub(lambda m: b[m.group(1)].replace('_', ' ') if m.group(1) in b else m.group(0), doc)


def atoms(ms):
    return [a for a, n in dict(ms).items() if n > 0] if ms else []


def replay(world, script, seed=1):
    """The trace's beats through the SITL's sampler: [(fired events, the state before, after)] per `run`."""
    from weights import sample, _events
    by_name = {e[2].name: e[2] for e in _events(Path(world).resolve())}
    state, beats = Counter(), []
    for raw in script.split('\n'):
        line = raw.split('%', 1)[0].strip()
        if not line:
            continue
        verb, _, rest = line.partition(' ')
        if verb == 'assert':
            for a in rest.split():
                state[a] += 1
        elif verb == 'retract':
            for a in rest.split():
                state[a] = max(0, state[a] - 1)
        elif verb == 'run':
            names, after = sample(world, +state, seed=seed)
            beats.append(([by_name[n] for n in names], Counter(+state), after))
            state = Counter(after)
    return beats


def cone(events, wanted):
    """The why-cone of the atoms in the beat: each event that produced one, and every earlier one that produced what
    a kept event consumed."""
    need, keep = set(wanted), [False] * len(events)
    for i in range(len(events) - 1, -1, -1):
        if need & set(atoms(events[i].produce)):
            keep[i] = True
            need |= set(atoms(events[i].consume))
    return [e for e, k in zip(events, keep) if k]


def traces(which):
    sims = [ONT / 'sim'] if which == 'composed' else [ONT / 'sim'] + sorted(p for p in [*ONT.glob('*/sim'), *ONT.glob('*/*/sim')] if p.is_dir())   # a unit at the root or in a group (behavior/agency)
    for sim in sims:
        world = sim / 'world.llp'
        if world.exists():
            for repl in sorted(sim.glob('*.repl')):
                yield world, repl


def check(which='all', out=sys.stdout):
    lines = docs()
    met = defaultdict(set)  # predicate -> the rules that left it
    faults = []
    for world, repl in traces(which):
        case = repl.relative_to(ONT)
        try:
            beats = replay(world, repl.read_text())
        except (RuntimeError, ValueError, OSError, KeyError) as exc:
            faults.append(f'{case}: not replayed: {str(exc)[:160]}')
            continue
        for events, before, after in beats:
            left = [a for a in atoms(after) if a not in before and a.split('(')[0] in TEMPLATED]
            for e in events:
                rule = e.name.split('[')[0]
                for a in atoms(e.produce):
                    p = a.split('(')[0]
                    if p not in TEMPLATED:
                        continue
                    met[p].add(rule)
                    doc = lines.get(rule, '')
                    said = bind(doc, e.name)
                    if not doc:
                        faults.append(f'{case}: {rule} leaves {p}, and has no sentence')
                    elif SLOT.search(said):
                        faults.append(f'{case}: {rule}: a slot unbound: {said!r} ({e.name})')
                    elif re.search(r'\b[a-z]+_[a-z_]+\b', said):
                        faults.append(f'{case}: {rule}: a name with its underscores: {said!r}')
            for a in left:
                if not any(lines.get(e.name.split('[')[0]) for e in cone(events, [a])):
                    faults.append(f'{case}: {a} left, and nothing in its cone can be said')
    for p in TEMPLATED:
        print(f'{p:12} {len(met[p]):3} rule(s)  {" ".join(sorted(met[p]))[:90]}', file=out)
    for f in sorted(set(faults)):
        print('FAULT', f, file=out)
    unmet = [p for p in TEMPLATED if not met[p]]
    if unmet:
        print('not met by any trace (no case here):', ' '.join(unmet), file=out)
    return sorted(set(faults)), unmet


if __name__ == '__main__':
    faults, _ = check(sys.argv[1] if len(sys.argv) > 1 else 'all')
    sys.exit(1 if faults else 0)
