"""The SITL's ontology gate: the composition's own director asked, between ticks, about every deed a request would do.

The stand-in for ontolink in the runtime (docs/ARCHITECTURE.md, "How the ontology is linked"). A request (a person's
intent on a member's card) is translated through the member's bridge into a deed on a class. The question,
`asked(D,K)` and `asker(R)`, is taken by the **real** director of the composition, the one that runs the routing,
between ticks (Live.take, by world: recorded, so a replay serves it again). The director answers during the tick; its
answer is read from its own state, then the question and the answer are taken back, so nothing of one question meets
the next (a role left from an earlier question would answer for another asker).

    shadow   the verdict is logged; every request goes as it would without the gate
    enforce  mild deeds go at once and are noted; a lasting deed waits for the verdict:
             go / held -> it goes; doubted -> the person is asked (their truth says if they consent);
             turned away / no answer -> it does not go, and Nina says why
A request the bridges do not make a deed of (a step inside a procedure, a reading) passes untouched in both modes.
One question a beat: more wait in order.
"""
import re
from pathlib import Path

ANSWERS = ('go', 'held', 'weigh', 'doubt', 'because', 'turned_away', 'propose', 'suggest', 'alert', 'review_lasting')


class Marks:
    """mild / lasting from the ontology's activity facts, through the classes' is_a (the deed's class or an ancestor)."""

    def __init__(self, root):
        o = Path(root) / 'ontology'
        acts = (o / 'activity/facts.llp').read_text()
        classes = (o / 'classes/facts.llp').read_text()
        self.mild = set(re.findall(r'\bmild\((\w+),\s*(\w+)\)', acts))
        self.lasting = set(re.findall(r'\blasting\((\w+),\s*(\w+)\)', acts))
        self.parent = {}
        for c, p in re.findall(r'\bis_a\((\w+),\s*(\w+)\)', classes):
            self.parent.setdefault(c, []).append(p)

    def _up(self, k):
        seen, todo = [], [k]
        while todo:
            c = todo.pop(0)
            if c not in seen:
                seen.append(c)
                todo += self.parent.get(c, [])
        return seen

    def of(self, d, k):
        for c in self._up(k):
            if (d, c) in self.lasting:
                return 'lasting'
            if (d, c) in self.mild:
                return 'mild'
        return None


class Gate:
    def __init__(self, live, director, skills, root, mode, log, people):
        if mode not in ('shadow', 'enforce'):
            raise ValueError('gate: shadow | enforce, not %r' % mode)
        self.live, self.director, self.skills, self.mode = live, director, skills, mode
        self.marks, self.log, self.people = Marks(root), log, people
        self.queue = []            # requests waiting for their question
        self.asked = None          # the request whose question is in the director now
        self.release_next = []     # requests allowed, to go at the next beat
        self.decisions = []

    def _deed(self, p):
        try:
            what = self.skills.of(p['member'], p['atom'])
        except ValueError as e:                      # one atom, two deeds: never guessed
            return None, 'ambiguous: %s' % e
        return (what, None) if isinstance(what, tuple) else (None, what)

    def request(self, k, p):
        """A request at beat k. -> the requests that go now."""
        deed, why = self._deed(p)
        if deed is None:
            self.log({'gate': 'pass', 'k': k, 'member': p['member'], 'atom': p['atom'], 'why': why})
            return [p]
        p = dict(p, deed=deed[0], cls=deed[1], mark=self.marks.of(*deed))
        self.queue.append(p)
        go_now = self.mode == 'shadow' or p['mark'] == 'mild'
        return [p] if go_now else []

    def before_tick(self, k):
        """Put the next question to the director (between ticks). -> the requests released by earlier verdicts."""
        out, self.release_next = self.release_next, []
        if self.asked is None and self.queue:
            p = self.queue.pop(0)
            role = p.get('role') or 'owner'
            if not self.live.take(self.director, ['+asked(%s,%s) 1' % (p['deed'], p['cls']), '+asker(%s) 1' % role], by='world'):
                raise RuntimeError('gate: the director took no question (does it have a host?)')
            self.asked = dict(p, role=role, k=k)
        return out

    def after_tick(self, k):
        """Read the director's answer to the question of this beat, take it back. -> the decision record, or None."""
        if self.asked is None:
            return None
        p, self.asked = self.asked, None
        counts = {a: n for a, n in self.live.agents.agents[self.director].repl.counts.items() if n > 0}
        pair = '(%s,%s)' % (p['deed'], p['cls'])
        have = {a.split('(')[0] for a in counts if a.endswith(pair) or (a.startswith('because(') and p['cls'] in a)}
        decision = ('turned_away' if 'turned_away' in have else 'doubted' if 'doubt' in have else
                    'go' if 'go' in have else 'held_nothing_against' if 'held' in have else 'no_answer')
        back = ['-%s %d' % (a, n) for a, n in sorted(counts.items())
                if a.split('(')[0] in ANSWERS + ('asked', 'asker')]
        if back:
            self.live.take(self.director, back, by='world')
        rec = {'kind': 'ask', 'k': k, 'member': p['member'], 'atom': p['atom'], 'deed': p['deed'], 'class': p['cls'],
               'asker': p['role'], 'mark': p['mark'], 'decision': decision, 'mode': self.mode,
               'concluded': sorted(a for a in counts if a.split('(')[0] in ANSWERS)}
        acted = 'went'
        if self.mode == 'enforce' and p['mark'] != 'mild':
            if decision in ('go', 'held_nothing_against'):
                self.release_next.append(p)
                acted = 'goes'
            elif decision == 'doubted':
                consents = any(person.consents(p['deed'], p['cls']) for person in self.people.values())
                acted = 'asked a person: %s' % ('yes, it goes' if consents else 'no, it does not go')
                if consents:
                    self.release_next.append(dict(p, origin='consent'))
            else:
                acted = 'refused (%s)' % decision
        rec['acted'] = acted
        self.decisions.append(rec)
        self.log({'gate': rec})
        return rec
