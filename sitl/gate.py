"""The SITL's ontology gate: the composition's own director asked, between ticks, about every deed a request would do.

The stand-in for ontolink in the runtime (docs/ARCHITECTURE.md, "How the ontology is linked"). A request (a person's
intent on a member's card) is translated through the member's bridge into a deed on a class. The question,
`asked(D,K)` and `asker(R)`, is taken by the **real** director of the composition, the one that runs the routing,
between ticks (Live.take, by world: recorded, so a replay serves it again). The director answers during the tick; its
answer is read from its own state, then the question and the answer are taken back, so nothing of one question meets
the next (a role left from an earlier question would answer for another asker).

    shadow   the verdict is logged; every request goes as it would without the gate
    enforce  mild deeds with permission go at once and are noted; other deeds wait for the verdict:
             go / held -> it goes; doubted -> the person is asked (their truth says if they consent);
             turned away / no answer -> it does not go, and Nina says why
A request the bridges do not make a deed of (a step inside a procedure, a reading) passes untouched in both modes.
One question a beat: more wait in order.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ontology'))
import ports  # noqa: E402
from ontology_feed import UNKINDED  # noqa: E402  (Skills.of: a verb over kinds asked with no kind)

ANSWERS = ('go', 'held', 'weigh', 'doubt', 'because', 'turned_away', 'propose', 'suggest', 'alert', 'review_lasting')
FACTS = Path(__file__).resolve().parents[1] / 'ontology' / 'behavior' / 'activity' / 'facts.llp'
# What reports a class going on in the SITL's world, by the ports that act on its devices (air: a unit running is
# airing, its heater heating; lights: lighting; a TV: viewing): nina-live reads the same from the ports (core/going.go).
SIGNS = (('Units', 'Running', 'airing'), ('Units', 'Heater', 'heating'), ('Lights', 'Lit', 'lighting'),
         ('TVs', 'On', 'viewing'))


def device_kept(facts=FACTS):
    """Her table of the classes a device keeps (activity's generated block: device_kept(K))."""
    return sorted(set(re.findall(r'\bdevice_kept\((\w+)\)\.', facts.read_text())))


class Marks:
    """The ontology's deed marks and role permissions used for immediate mild deeds."""

    def __init__(self, root):
        o = Path(root) / 'ontology'
        sys.path.insert(0, str(o))
        import units  # where a unit of hers is (behavior/activity): ontology/units.py
        unit = lambda n: o / units.at(str(o), n)
        acts = (unit('activity') / 'facts.llp').read_text()
        classes = (o / 'classes/facts.llp').read_text()
        agency = re.sub(r'%[^\n]*', '', (unit('agency') / 'facts.llp').read_text())
        self.free = set(re.findall(r'\bfree\((\w+)\)', agency))
        self.may = set(re.findall(r'\bmay\((\w+),\s*(\w+)\)', agency))
        self.barred = set(re.findall(r'\bbarred\((\w+),\s*(\w+)\)', agency))
        self.mild = set(re.findall(r'\bmild\((\w+),\s*(\w+)\)', acts))
        self.lasting = set(re.findall(r'\blasting\((\w+),\s*(\w+)\)', acts))
        self.parent = {}
        for c, p in re.findall(r'\b(?:sub_class|is_a)\((\w+),\s*(\w+)\)', classes):
            self.parent.setdefault(c, []).append(p)

    def permits(self, role, deed):
        grant = (role, deed)
        return grant not in self.barred and (role in self.free or grant in self.may)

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
            what = self.skills.of(p['member'], p['atom'], (p.get('subject') or {}).get('kind'))
        except ValueError as e:                      # one atom, two deeds: never guessed
            return None, 'ambiguous: %s' % e
        return (what, None) if isinstance(what, tuple) else (None, what)

    @staticmethod
    def _role(p):
        role = p.get('role') or 'service'
        return 'service' if role == 'owner' and p.get('origin') != 'voice' else role

    def request(self, k, p):
        """A request at beat k. -> the requests that go now."""
        deed, why = self._deed(p)
        if why == UNKINDED:      # a verb over kinds on a device of no known kind: refused, never guessed (nina-live
            rec = {'kind': 'ask', 'k': k, 'member': p['member'], 'atom': p['atom'], 'deed': None, 'class': None,  # kinds.go)
                   'asker': self._role(p), 'mark': None, 'decision': UNKINDED, 'mode': self.mode, 'concluded': [],
                   'acted': 'went (shadow)' if self.mode == 'shadow' else 'refused (unkinded: the device named is of no known kind)'}
            self.decisions.append(rec)
            self.log({'gate': rec})
            return [p] if self.mode == 'shadow' else []
        if deed is None:
            self.log({'gate': 'pass', 'k': k, 'member': p['member'], 'atom': p['atom'], 'why': why})
            return [p]
        p = dict(p, deed=deed[0], cls=deed[1], mark=self.marks.of(*deed))
        p.pop('approval', None)
        go_now = self.mode == 'shadow' or (p['mark'] == 'mild' and self.marks.permits(self._role(p), p['deed']))
        self.queue.append(dict(p, went_now=go_now))
        return [p] if go_now else []

    def act(self, k, member, rule, bridges, request_id=None, *, args, approvals):
        """A member's rule fired that its bridge offers as a deed (offers keyed by the rule, G1): asked of the director
        after the fact. A rule that fired cannot be held back, so this is always shadow; to enforce it the rule
        itself must wait for the verdict (the rules' redesign against the ontology)."""
        if request_id is not None:                      # it carries out a request already asked: not asked twice
            return
        for name, o in ((bridges.get(member) or {}).get('offers') or {}).items():
            own_rule = name == rule or rule in o.get('fired', ())
            if (own_rule or rule == o.get('cmd')) and o.get('deed') and o.get('class'):
                # A rule-keyed offer describes Nina's own act. `hers` governs reverse routing to a card.
                role = 'nina' if own_rule or o.get('hers') else 'service'
                deed, cls = o['deed'], o['class']
                question = {'member': member, 'atom': rule, 'deed': deed, 'cls': cls,
                            'mark': self.marks.of(deed, cls), 'role': role, 'act': True}
                scope = o.get('approval_scope')
                # A world reading belongs to this act and follows it into the question queue.
                if scope and len(scope) == len(args):
                    approval = (f'consented({deed},{cls})', tuple(zip(scope, args)))
                    if approval in approvals:
                        approvals.remove(approval)
                        question['approval'] = approval[0]
                self.queue.append(question)
                self.log({'gate': 'act', 'k': k, 'member': member, 'rule': rule, 'deed': o['deed'], 'class': o['class']})
                return

    def before_tick(self, k):
        """Put the next question to the director (between ticks). -> the requests released by earlier verdicts."""
        out, self.release_next = self.release_next, []
        if self.asked is None and self.queue:
            p = self.queue.pop(0)
            role = self._role(p)
            lines = ['+asked(%s,%s) 1' % (p['deed'], p['cls']), '+asker(%s) 1' % role]
            if p.get('approval'):
                # the people's approval, as her host gives it (one protocol, the user 2026-12-12: the office has no
                # consent of its own): the held deed asked through security, and their yes from the room
                lines += ['+confirm_asked(%s,%s,rules) 1' % (p['deed'], p['cls']),
                          '+confirm_given(%s,%s,room) 1' % (p['deed'], p['cls'])]
            if not self.live.take(self.director, lines, by='world'):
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
        # security's yes (consented) releases the held deed, as her host does with the runtime's Yes
        decision = ('turned_away' if 'turned_away' in have else 'go' if 'consented' in have else
                    'doubted' if 'doubt' in have else
                    'go' if 'go' in have else 'held_nothing_against' if 'held' in have else 'no_answer')
        back = ['-%s %d' % (a, n) for a, n in sorted(counts.items())
                if a.split('(')[0] in ANSWERS + ('asked', 'asker', 'consented', 'confirm_asked', 'confirm_given', 'ask_person')]
        if back:
            self.live.take(self.director, back, by='world')
        rec = {'kind': 'ask', 'k': k, 'member': p['member'], 'atom': p['atom'], 'deed': p['deed'], 'class': p['cls'],
               'asker': p['role'], 'mark': p['mark'], 'decision': decision, 'mode': self.mode,
               'concluded': sorted(a for a in counts if a.split('(')[0] in ANSWERS)}
        if p.get('approval'):
            rec['approval'] = p['approval']
        acted = 'went'
        if p.get('act'):
            acted = 'already done (a fired rule: asked after the fact)'
        elif not p['went_now']:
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


class Hers:
    """The other way: what a plugin reports becomes her ontology's input (its bridge's `reports` and `noted`), and her own
    proposals (`propose(D,K)`, `suggest(D,K)`) are carried out through the card that offers the deed (the bridge's
    `offers`), as plugins/kitchen/joint.py plays it, here against the composition's own director.
    tell(k) puts what the members reported this beat into the director (between ticks); after the director's tick,
    proposals(k) reads her propose/suggest, takes them back and returns the requests that carry them out."""

    def __init__(self, live, director, workspace, cards, log, people, mode):
        self.live, self.director, self.cards, self.log, self.people, self.mode = live, director, cards, log, people, mode
        self.bridges = ports.of(workspace)
        self.pending = []          # atoms to tell the director at the next boundary
        self.frame = {}            # a report's frame (minutes ...) for the proposal it leads to
        self.register = []         # what goes on (RUNTIME 1.3): classes begun and not ended, from noted(begin|end, K)
        self.ended = set()         # end receipts since the last director beat
        self.questions = []        # the world's edges, one a beat (RUNTIME 1.4)
        self.levels = {}           # quality -> the level last seen, for its edges
        self.start_hour = 19.0     # the scenario's clock: seconds from this hour of the day
        self.outside = {}          # the weather's levels outside (the scenario's `outside`): readings with each edge
        self.kept = device_kept()  # the classes a device keeps: the world's family going(class, sphere) is stated for them
        self.family = set()        # its rows standing in the director now: going_on(K,here) | still(K,here)

    def heard(self, k, member, produced):
        """A member's fired rule produced these atoms this beat: its reports and its done verbs, in her terms."""
        b = self.bridges.get(member) or {}
        for atom in produced:
            name = atom.split('(')[0]
            m = (b.get('reports') or {}).get(name)
            if m is not None:
                self.pending += list(m.get('edges') or []) + list(m.get('readings') or [])
                if m.get('idea'):
                    self.pending.append('idea(%s,%s)' % tuple(m['idea']))
                    self.frame[tuple(m['idea'])] = {'from': member, 'report': name}
                if m.get('noted'):
                    self.pending.append('noted(%s,%s)' % tuple(m['noted']))
                    self._registered(*m['noted'])
                self.log({'hers': 'report', 'k': k, 'member': member, 'report': name, 'tells': list(self.pending)})
            if name == 'done' and atom != 'done':
                verb = atom[5:-1]
                if verb in (b.get('noted') or {}):
                    self.pending.append('noted(%s,%s)' % tuple(b['noted'][verb]))
                    self._registered(*b['noted'][verb])
                    self.log({'hers': 'noted', 'k': k, 'member': member, 'verb': verb, 'going': list(self.register)})

    def _registered(self, deed, cls):
        if deed == 'begin' and cls not in self.register:
            self.register.append(cls)
        elif deed == 'end':
            self.ended.add(cls)
            if cls in self.register:
                self.register.remove(cls)

    def drain_ended(self):
        ended, self.ended = self.ended, set()
        return ended

    def part(self, t):
        h = (self.start_hour + t / 3600.0) % 24
        return 'morning' if 6 <= h < 12 else 'day' if 12 <= h < 18 else 'evening' if 18 <= h < 22 else 'night'

    def world(self, k, state, t):
        """The semantic world's state at this settle: a quality whose level changed is an edge, became(Q, here, L)."""
        presence = [v for v in (state.get('Presence') or {}).values() if v]
        seen = {}
        if presence:
            seen['presence'] = 'high' if 'occupied' in presence else 'low'
        tc = [c.get('C') for c in (state.get('Climate') or {}).values() if c and c.get('C') is not None]
        if tc:
            m = max(tc)
            seen['temperature'] = 'high' if m >= 26 else 'low' if m <= 18 else 'fair'
        rh = [c.get('RH') for c in (state.get('Climate') or {}).values() if c and c.get('RH') is not None]
        if rh:
            m = max(rh)
            seen['humidity'] = 'high' if m >= 65 else 'low' if m <= 40 else 'fair'
        for q, lv in sorted(seen.items()):
            if self.levels.get(q) not in (None, lv):            # the edge keeps the readings of its own beat
                self.questions.append(['became(%s,here,%s)' % (q, lv)] + ['at(%s,here)' % c for c in self.register]
                                      + ['part(%s)' % self.part(t)]
                                      + ['level_is(%s,outside,%s)' % kv for kv in sorted(self.outside.items())])
                self.log({'hers': 'edge', 'k': k, 'became': [q, 'here', lv], 'going': list(self.register)})
            self.levels[q] = lv
        self.now_part = self.part(t)
        self.going(k, state)

    def going(self, k, state):
        """The world's family going(class, sphere), as nina-live's host states it (core/going.go): in her here, each class
        a device keeps is still unless a device's reading there reports it going on. Its rows stand in the director (her
        rules read them with $, at any later beat: a person's yes to an offer is one), and only a change is put."""
        on = {c for sec, field, c in SIGNS for d in (state.get(sec) or {}).values() if d and d.get(field)}
        rows = {('going_on(%s,here)' if c in on else 'still(%s,here)') % c for c in self.kept}
        if rows == self.family:
            return
        change = ['-%s 1' % a for a in sorted(self.family - rows)] + ['+%s 1' % a for a in sorted(rows - self.family)]
        if not self.live.take(self.director, change, by='world'):
            raise RuntimeError('hers: the director took nothing')
        self.family = rows
        self.log({'hers': 'going', 'k': k, 'on': sorted(on & set(self.kept))})

    def tell(self, k):
        """At most one thing a beat into the director: a report's atoms, else one world edge with its readings."""
        if self.pending:
            atoms, self.pending = self.pending, []
        elif self.questions:
            atoms = self.questions.pop(0)
        else:
            return
        if not self.live.take(self.director, ['+%s 1' % a for a in atoms], by='world'):
            raise RuntimeError('hers: the director took nothing')

    def proposals(self, k, gate_role='nina'):
        counts = {a: n for a, n in self.live.agents.agents[self.director].repl.counts.items() if n > 0}
        out, back = [], []
        for a, n in sorted(counts.items()):
            kind = a.split('(')[0]
            if kind not in ('propose', 'suggest'):
                continue
            back.append('-%s %d' % (a, n))
            d, c = a[len(kind) + 1:-1].split(',')
            req = self._request(d, c)
            if kind == 'suggest':
                yes = any(p.consents(d, c) for p in self.people.values())
                acted = 'suggested to a person: %s' % ('yes' if yes else 'no')
                if not yes:
                    req = None
            else:
                acted = 'her own: carried out' if req else 'her own: no card offers it'
            if self.mode == 'shadow':
                acted, req = 'shadow (%s)' % acted, None
            self.log({'hers': kind, 'k': k, 'deed': d, 'class': c, 'request': req and req['atom'], 'acted': acted})
            if req:
                out.append(req)
        for a, n in counts.items():                    # what she no longer needs: ideas, the because of a proposal
            if a.split('(')[0] in ('idea', 'because', 'because_from', 'became', 'at', 'part', 'level_is', 'noted') and n > 0:
                back.append('-%s %d' % (a, n))
        if back:
            self.live.take(self.director, back, by='world')
        return out

    def _request(self, d, c):
        """The card request that carries out deed D on class C: the first bridge offer for it, its slots from the frame."""
        for member, b in sorted(self.bridges.items()):
            for verb, o in (b.get('offers') or {}).items():
                if o.get('hers') is not False and (o.get('deed'), o.get('class')) == (d, c):
                    args = {k: (10 if v == '*' else v) for k, v in (o.get('where') or {}).items()}
                    args.setdefault('subject', 'the %s' % c)
                    got = self.cards.atom({'domain': member, 'intent': verb, **args})
                    if got[1]:
                        return {'member': member, 'atom': got[1], 'origin': 'nina', 'role': 'nina'}
        return None
