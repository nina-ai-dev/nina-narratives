"""Her ontology, fed at runtime (ontology/RUNTIME.md step 1): the requests and what became of them. It only watches.

The director's own program runs in a session of its own, one question a beat (RUNTIME 1.4): the question and its
readings go in, the rules run to quiescence, the conclusions are read, and everything goes out again but the
ontology's memory (going, awaits). So nothing left of one question meets the next: not a request that got no answer,
not a role, not a weigh. (The composition's own director has no host, so no line can be handed to it between ticks;
a host for it would change the certified image.)

Permissions are open for now (the user, 2026-12-01: a security ontology will have them): every request is asked as the
owner's, and where it really came from is kept beside it (`origin`), never shown to the rules.

A rules' answer, no answer and a failure are three things: `no_answer` (the deed is not marked, or does not apply) is
a decline; DirectorFailed fails the act, and is never a decline.
"""
import os
import re
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MEMORY = ('going', 'awaits')
ANSWERS = ('go', 'held', 'weigh', 'doubt', 'because', 'turned_away', 'propose', 'suggest')
ORIGINS = ('voice', 'task', 'message', 'nina', 'unknown')
OPEN_ROLE = 'owner'


class DirectorFailed(Exception):
    """The director did not finish its beat: a failure, not a "no" and not silence."""


class Ambiguous(ValueError):
    """One command atom is two different deeds in the ontology's terms: never guessed."""


def words(path):
    """A YAML file with every scalar as it is written: a plain ON or OFF is a verb here, never a boolean."""
    return yaml.load(Path(path).read_text(), Loader=yaml.BaseLoader)


def metisc():
    return os.environ.get('METISC') or str(ROOT / '../perotheia-packages/metis-lang/src/metisc')


class Skills:
    """Each package's command atoms as deeds on classes (ontology/skills.yaml, through its intent.yaml)."""

    def __init__(self, packages, skills=ROOT / 'ontology/skills.yaml'):
        self.spec, self.deeds, self.ends = words(skills), {}, {}
        for d, verbs in self.spec.items():
            f = Path(packages) / d / 'intent.yaml'
            if not isinstance(verbs, dict) or not f.is_file():
                continue
            # its outcome predicates, in its own words (music says ok and no): predicate -> done | refused
            self.ends[d] = words(f).get('outcomes') or {}
            for row in words(f).get('map') or []:
                pred = re.split(r'[({]', row['atom'])[0]
                what = verbs.get(row['verb'])
                what = tuple(what) if isinstance(what, list) else what
                self.deeds.setdefault((d, pred), {})[row['verb']] = what

    def of(self, member, atom):
        """(deed, class), or `reads` / `replays`, or None when nothing says what it is."""
        if isinstance(self.spec.get(member), str):
            return self.spec[member]
        known = set(self.deeds.get((member, atom.split('(')[0]), {}).values())
        if len(known) > 1:
            raise Ambiguous('%s %s: %s' % (member, atom, sorted(map(str, known))))
        return known.pop() if known else None


class Director:
    """The director's program in a session of its own."""

    def __init__(self, program, seed=1, timeout=30):
        self.program, self.seed, self.timeout = Path(program).resolve(), seed, timeout
        self.start = Counter()
        for a, n in re.findall(r'^#init (\S+)(?: (\d+))?', self.program.read_text(), re.M):
            self.start[a] += int(n or 1)
        self.memory = Counter()

    def beat(self, atoms):
        """→ (the rules fired, the state after). The memory changes only when the beat is finished."""
        state = self.start + self.memory + Counter(atoms)
        fd, path = tempfile.mkstemp(suffix='.llp', prefix='onto-beat-')
        try:
            with os.fdopen(fd, 'w') as f:
                f.write('catalog beat 1.\nprovenance text "one beat of the director" "2026-12-01".\n')
                f.write('include "%s".\n' % self.program.name)
                f.writelines('#init %s %d\n' % (a, n) for a, n in sorted(state.items()))
                f.write('#steps 200\n#seeds 1\n')
            try:
                r = subprocess.run([metisc(), '--run', path], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                                   timeout=self.timeout, env=dict(os.environ, METIS_CATALOG=str(self.program.parent)))
            except (subprocess.TimeoutExpired, OSError) as e:
                raise DirectorFailed(str(e)[:200]) from e
        finally:
            os.unlink(path)
        fired, final = re.search(r'^T 1 (.*)$', r.stdout, re.M), re.search(r'^F 1 (\S+) ?(.*)$', r.stdout, re.M)
        if r.returncode or not fired or not final:
            raise DirectorFailed((r.stderr or r.stdout or 'no answer').strip()[:200])
        after = Counter({a: int(n) for a, n in (x.rsplit(':', 1) for x in final.group(2).split())})
        rules = [] if fired.group(1) == '-' else [x.split('[')[0] for x in fired.group(1).split()]
        if len(rules) >= 200:
            raise DirectorFailed('not quiet after 200 steps')
        self.memory = Counter({a: n for a, n in after.items() if a.split('(')[0] in MEMORY})
        return rules, after


class Feed:
    def __init__(self, program, packages, log, seed=1):
        self.skills, self.director, self.log = Skills(packages), Director(program, seed), log
        self.open, self.was = [], {}                  # (beat, request) until it ends

    def ask(self, member, atom, origin, readings=()):
        """A request, as it comes in. → what is logged: the deed and class, and the director's decision. Step 1 does
        nothing with it."""
        if origin not in ORIGINS:
            origin = 'unknown'
        rec = {'member': member, 'atom': atom, 'origin': origin, 'asked_as': OPEN_ROLE}
        try:
            what = self.skills.of(member, atom)
        except Ambiguous as e:
            return self._said('ask', rec, decision='unmapped', why=str(e))
        if not isinstance(what, tuple):
            return self._said('ask', rec, decision={'reads': 'reads', 'replays': 'replays'}.get(what, 'unmapped'))
        rec.update(deed=what[0], **{'class': what[1]})
        question = ['asked(%s,%s)' % what, 'asker(%s)' % OPEN_ROLE]
        try:
            fired, after = self.director.beat(question + list(readings))
        except DirectorFailed as e:
            return self._said('ask', rec, decision='director_failed', why=str(e))
        names = {a.split('(')[0] for a in after}
        decision = ('turned_away' if 'turned_away' in names else 'go' if 'go' in names else
                    'doubted' if 'held' in names and 'doubt' in names else
                    'held_nothing_against' if 'held' in names and 'weigh' in names else 'no_answer')
        return self._said('ask', rec, decision=decision, fired=fired,
                          concluded=sorted(a for a in after if a.split('(')[0] in ANSWERS))

    def done(self, asked):
        """What was asked was done: the director hears of it. Only what happened is noted."""
        if 'deed' not in asked:
            return None
        rec = {k: asked[k] for k in ('member', 'atom', 'deed', 'class')}
        try:
            fired, _ = self.director.beat(['noted(%s,%s)' % (asked['deed'], asked['class'])])
        except DirectorFailed as e:
            return self._said('noted', rec, decision='director_failed', why=str(e))
        return self._said('noted', rec, fired=fired, memory=dict(sorted(self.director.memory.items())))

    # ── what became of it: only an outcome NEW in this tick counts, and only when it is plain whose it is ──
    WAIT = 3       # beats an outcome may take

    def ends(self, member, counts):
        """(done, refused) among the member's atoms now."""
        n = Counter()
        for a, c in counts.items():
            n[self.skills.ends.get(member, {}).get(str(a).split('(')[0])] += c
        return n['done'], n['refused']

    def before(self, counts_of):
        self.was = {m: self.ends(m, counts_of(m)) for m in {r['member'] for _, r in self.open}}

    def after(self, k, counts_of):
        for m, (done0, refused0) in sorted(self.was.items()):
            mine = [r for _, r in self.open if r['member'] == m]
            done, refused = self.ends(m, counts_of(m))
            done, refused = max(done - done0, 0), max(refused - refused0, 0)
            if not done and not refused:
                continue
            self.open = [(k0, r) for k0, r in self.open if r['member'] != m]
            if (done, refused) == (len(mine), 0):
                for r in mine:
                    self.done(r)
            elif (done, refused) == (0, len(mine)):
                for r in mine:
                    self._said('ended', {x: r[x] for x in ('member', 'atom')}, outcome='refused')
            else:                                       # some done, some not, or too many: whose is it?
                self._said('ended', {'member': m, 'atoms': [r['atom'] for r in mine]}, outcome='unmatched',
                           done=done, refused=refused)
        late = [(k0, r) for k0, r in self.open if k - k0 >= self.WAIT]
        self.open = [(k0, r) for k0, r in self.open if k - k0 < self.WAIT]
        for _, r in late:
            self._said('ended', {x: r[x] for x in ('member', 'atom')}, outcome='none')

    def _said(self, kind, rec, **more):
        rec = dict(rec, kind=kind, **more)
        self.log(rec)
        return rec
