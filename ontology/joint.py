#!/usr/bin/env python3
"""A domain and the ontology together: two programs, each on its own, and this script as the link between them, by the
domain's port and intent.yaml (no Go, no model, no world: what the world says is given by hand). The steps are
the domain's own, in joint.yaml beside its port. One script for every domain: none has a copy.

    METISC=… ontology/joint.py devices/lights [-v]

A step of joint.yaml is one of
  ask: VERB, as: ROLE, slots: {slot: handle}   a request. Asked of the ontology as the port says; only when it lets it
                                               through do the domain's rules see its command (intent.yaml's map).
    with: [atom…]                              what the world says of it, to the ontology
    answer: go | held | doubt | turned_away | none, or own: no deed of hers (a question): she is not asked
    rule: light_on[L=l1]                       the rule that ended it ("none": the domain was never asked)
    ends: done | refused | none
  world: [+atom, -atom…]                       what the domain's host reads, before its next beat
  shown: true | false                          a reading came, after the last act sent: it shows it, or it does not
  beat: true, rule: RULE                       the domain alone, with no request: the ontology is told nothing
  tell: [atom…], says: [atom…]                 an edge of the world to the ontology, and all it answers (but causes)
and any of them may have  going: {class: n}    what the ontology remembers as going, after it (what is not named: 0).
An ask or a beat may also say  fired: [RULE…]   every rule of the domain that fired in that beat, in order (a rule that
                                               changes what is on is followed by the two halves of the change).
A done act is only sent, and noted when a reading shows it; with notes(..) in the port for its verb, at once.
"""
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import units  # noqa: E402  (where a unit of hers is: units.py)
sys.path.insert(0, str(HERE))
import ports  # noqa: E402
from weights import sample  # noqa: E402

KEEP = 'going'
SAYS = ('propose', 'suggest', 'alert', 'doubt', 'go', 'held', 'turned_away')
KEYS = {'say', 'ask', 'as', 'class', 'slots', 'with', 'answer', 'rule', 'ends', 'world', 'shown', 'beat', 'tell', 'says', 'going',
        'fired'}
METISC = os.environ.get('METISC') or str(HERE / '../../perotheia-packages/metis-lang/src/metisc')


class Failed(Exception):
    """A program did not answer: never taken for silence."""


class Program:
    """One program, from its own start on (the wire's I line: an #init over a type is each of its members, which the
    compiler counts out); its state goes on from one beat to the next. Who is there is the program's own #member lines."""

    def __init__(self, path, shared_root=None, *, weighted=False):
        self.path, self.state, self.atoms, self.makes = Path(path).resolve(), Counter(), None, {}
        self.lines = None
        self.weighted = weighted
        self.env = dict(os.environ, METIS_CATALOG=str(self.path.parent))
        if shared_root is not None and not self.env.get('METIS_HOME'):
            self.env['METIS_HOME'] = str(shared_root)
        self.there = re.findall(r'^#member .*$', self.path.read_text(), re.M)
        start = next((x.split()[1:] for x in self.wire() if x.startswith('I ')), [])
        self.state.update({a: int(n) for a, n in zip(start[::2], start[1::2])})

    def wire(self):
        """The ground program's lines ([]: it has none; known() says so when a step needs them)."""
        if self.lines is None:
            r = subprocess.run([METISC, '--wire', str(self.path)], capture_output=True, text=True, timeout=60,
                               env=self.env)
            self.lines = [] if r.returncode else r.stdout.splitlines()
        return self.lines

    def known(self):
        """Every ground atom some rule uses or makes. Any other is a slip (a wrong word, a wrong type): nothing would
        ever read it, and a step with it would pass and say nothing."""
        if self.atoms is None:
            lines = [x for x in self.wire() if x.startswith('E ')]
            for x in lines:   # E n n n NAME ; c atoms used ; o atoms made ; p atoms read
                head, *parts = x.split(' ; ')
                made = [q[2:] for q in parts if q.startswith('o ')]
                self.makes[head.split()[-1]] = set(made[0].split()[::2]) if made else set()
            events = '\n'.join(lines)
            self.atoms = set(re.findall(r'(?<![\w\[])[a-z]\w*(?:\([^()]*\))?', events))
            if not events:
                raise Failed('%s: no ground events' % self.path.name)
        return self.atoms

    def beat(self, atoms=()):
        """→ (the rules that fired, with what they bound, in order; the state after)."""
        if self.weighted:
            try:
                return sample(self.path, self.state + Counter(atoms))
            except (RuntimeError, ValueError, OSError) as exc:
                raise Failed(str(exc)) from exc
        fd, case = tempfile.mkstemp(suffix='.llp', prefix='joint-')
        try:
            with os.fdopen(fd, 'w') as f:
                f.write('catalog joint_case 1.\nprovenance text "one beat" "2026-12-01".\ninclude "%s".\n' % self.path.name)
                f.writelines(x + '\n' for x in self.there)
                f.writelines('#init %s %d\n' % (a, n) for a, n in sorted((self.state + Counter(atoms)).items()))
                f.write('#steps 200\n#seeds 1\n')
            r = subprocess.run([METISC, '--run', case], capture_output=True, text=True, timeout=60,
                               env=self.env)
        finally:
            os.unlink(case)
        t, f = re.search(r'^T 1 (.*)$', r.stdout, re.M), re.search(r'^F 1 (\S+) ?(.*)$', r.stdout, re.M)
        if r.returncode or not t or not f:
            raise Failed((r.stderr or r.stdout or 'no answer').strip()[:400])
        fired = [] if t.group(1) == '-' else t.group(1).split()
        if len(fired) >= 200:
            raise Failed('not quiet after 200 steps')
        return fired, Counter({a: int(n) for a, n in (x.rsplit(':', 1) for x in f.group(2).split())})


def name(atom):
    return atom.split('(')[0]


def left(atom):
    """An edge about a quality that is left to a domain of the home: no rule takes it, on purpose. Nothing else is let
    through, and not a word or a level she does not know."""
    facts = re.sub(r'%.*', '', (HERE / units.at(str(HERE), 'qualities') / 'facts.llp').read_text())
    m = re.fullmatch(r'became\((\w+),(\w+),(\w+)\)', atom)
    if not m or m.group(1) not in re.findall(r'left_to_domain\((\w+)\)\.', facts):
        return False
    src = '\n'.join(re.sub(r'%.*', '', p.read_text()) for p in map(Path, units.files(str(HERE))))
    return m.group(2) in names(src, 'sphere') and m.group(3) in names(src, 'level')


def names(source, kind):
    """The members of a type of the ontology, from its source."""
    m = re.search(r'type %s \{([^}]*)\}' % kind, source)
    return set(m.group(1).split()) if m else set()


class Joint:
    def __init__(self, folder):
        folder = Path(folder).absolute()
        self.folder = folder.resolve()
        self.b, self.intent = ports.read(self.folder), ports.words(self.folder / 'intent.yaml')
        # A linked plugin includes ../shared and ../iface. In a separate
        # worktree its own sibling links may point at a differently named checkout.
        shared_root = folder.parent / 'shared' if folder.is_symlink() else None
        self.domain = Program(self.folder / ports.words(self.folder / 'domain.yaml')['program'], shared_root)
        self.onto = Program(HERE / 'sim' / 'world.llp', weighted=True)
        self.ends = self.intent.get('outcomes') or {}
        self.sent, self.fired, self.beat_fired = [], set(), None

    def note(self, dk):
        """An act that happened: the link notes any, also a set, which no rule uses."""
        self.tell(['noted' + dk], own=True)

    def tell(self, atoms, own=False):
        odd = [] if own else [a for a in atoms if a not in self.onto.known() and not left(a)]
        if odd:
            raise Failed('%s: no atom any rule of the ontology uses' % odd)
        fired, st = self.onto.beat(atoms)
        new = st - self.onto.state
        self.onto.state = Counter({a: n for a, n in st.items() if name(a) == KEEP})
        return fired, new

    def command(self, verb, slots):
        """The verb's command atom: the row of intent.yaml's map whose slots are all given, the most of them first."""
        rows = []
        for row in self.intent['map']:
            want = re.findall(r'\{(\w+)(?::\w+)?\}', row['atom'])
            if row['verb'] == verb and all(w in slots for w in want):
                rows.append((len(want), re.sub(r'\{(\w+)(?::\w+)?\}', lambda m: slots[m.group(1)], row['atom'])))
        if not rows:
            raise Failed('no command of %s takes %s' % (verb, slots))
        return max(rows)[1]

    def act(self, command=None):
        """One beat of the domain. → (the rule that made the outcome, as the package's reply names it: others may fire
        after it; with no outcome, the last that fired; done, refused or none)."""
        fired, st = self.domain.beat([command] if command else [])
        self.fired |= {f.split('[')[0] for f in fired}
        self.beat_fired = fired
        how = {self.ends[name(a)] for a in st if name(a) in self.ends}
        if len(how) > 1 or command and st[command]:
            raise Failed('%s: %s, and %d of it left' % (command, sorted(how), st[command]))
        self.domain.state = Counter({a: n for a, n in st.items() if name(a) not in self.ends})
        self.domain.known()
        enders = [f for f in fired if any(name(a) in self.ends for a in self.domain.makes.get(f, ()))]
        if bool(enders) != bool(how) or len(enders) > 1:
            raise Failed('%s ended by %s, as %s' % (command, enders, sorted(how)))
        return (enders or fired[-1:] or ['none'])[0], (how.pop() if how else 'none')

    def ask(self, s):
        """→ (the ontology's answer, the rule, how it ended)."""
        verb, o = s['ask'], (self.b.get('offers') or {}).get(s['ask'])
        if o is None:
            internal = self.b.get('kind') in ('reads', 'replays') and verb in {v['verb'] for v in self.intent['verbs']}
            if verb not in (self.b.get('own') or {}) and not internal:
                raise Failed('%s is no verb of its port' % verb)
            return ('own',) + self.act(self.command(verb, s.get('slots') or {}))
        deed, cls = o['deed'], o['class']
        if cls is None:
            # a verb over kinds (the devices card over kinds): its deed is on the class of hers the called device's kind
            # is, as its host declares it by the device's label; the step says that class, and the port's kinds give its deed
            mine = [d for d, k in o.get('kinds') or [] if k == s.get('class')]
            if not mine:
                raise Failed('%s is a verb over kinds %s: the step says the class of what it calls (class:)'
                             % (verb, sorted(k for _, k in o.get('kinds') or [])))
            deed, cls = mine[0], s['class']
        elif 'class' in s and s['class'] != cls:
            raise Failed('%s is on %s, not %s' % (verb, cls, s['class']))
        dk = '(%s,%s)' % (deed, cls)
        _, new = self.tell(['asked' + dk, 'asker(%s)' % s['as']] + list(s.get('with') or []))
        answer = ('turned_away' if new['turned_away' + dk] else 'doubt' if new['doubt' + dk] else 'go' if new['go' + dk]
                  else 'held' if new['held' + dk] and new['weigh' + dk] else 'none')
        if answer not in ('go', 'held'):
            return answer, 'none', 'none'
        rule, end = self.act(self.command(verb, s.get('slots') or {}))
        if end == 'done':
            if verb in (self.b.get('noted') or {}):
                self.note(dk)
            else:
                self.sent.append(dk)
        return answer, rule, end

    def step(self, s):
        """→ what is not as the step says."""
        wrong, odd = [], set(s) - KEYS
        self.beat_fired = None
        kinds = [k for k in ('ask', 'world', 'shown', 'beat', 'tell') if k in s]
        if odd or len(kinds) != 1 or 'say' not in s:
            return ['the step itself: %s %s' % (kinds, sorted(odd))]

        def same(what, got):
            if what not in s:
                wrong.append('the step does not say its ' + what)
            elif s[what] != got:
                wrong.append('%s %s, not %s' % (what, got, s[what]))
        if kinds == ['ask']:
            for what, got in zip(('answer', 'rule', 'ends'), self.ask(s)):
                same(what, got)
        elif kinds == ['world']:
            for a in s['world']:
                atom, st = a[1:].replace(' ', ''), self.domain.state
                if a[0] not in '+-' or atom not in self.domain.known():
                    wrong.append('%s is no atom any rule of the domain uses (+atom or -atom)' % a)
                elif a[0] == '+':
                    st[atom] += 1
                elif st[atom] < 1:
                    wrong.append('%s is not there to take away' % atom)
                else:
                    st[atom] -= 1
            self.domain.state = +self.domain.state
        elif kinds == ['shown']:
            if not self.sent:
                wrong.append('nothing was sent')
            elif s['shown'] == 'true':
                self.note(self.sent.pop())
            else:
                self.sent.pop()
        elif kinds == ['beat']:
            same('rule', self.act()[0])
        else:
            _, new = self.tell(s['tell'])
            same('says', sorted(a for a in new if name(a) in SAYS))
        if 'fired' in s:
            if kinds[0] not in ('ask', 'beat'):
                wrong.append('fired is for an ask or a beat')
            elif s['fired'] != (self.beat_fired or []):
                wrong.append('fired %s, not %s' % (self.beat_fired or [], s['fired']))
        going = {a[len(KEEP) + 1:-1]: n for a, n in self.onto.state.items()}
        if 'going' in s and {k: int(v) for k, v in (s['going'] or {}).items() if int(v)} != going:
            wrong.append('going %s, not %s' % (going, s['going']))
        return wrong


def run(folder, steps=None):
    """→ [(what the step says, what is wrong)]."""
    j, out = Joint(folder), []
    for s in steps if steps is not None else ports.words(Path(folder) / 'joint.yaml')['steps']:
        try:
            out.append((s.get('say', '?'), j.step(s)))
        except Failed as e:
            out.append((s.get('say', '?'), ['FAILED: %s' % e]))
            break
    return out, j


def main():
    out, j = run(sys.argv[1])
    bad = [w for _, w in out if w]
    for say, w in out:
        if w or '-v' in sys.argv:
            print('  %s  %s%s' % ('FAIL' if w else 'pass', say, '   [%s]' % '; '.join(w) if w else ''))
    print('%s: %d steps, %d rules of the domain fired: %s' % (j.folder.name, len(out), len(j.fired), 'SOME FAIL' if bad or not out else 'ALL PASS'))
    return 1 if bad or not out else 0


if __name__ == '__main__':
    sys.exit(main())
