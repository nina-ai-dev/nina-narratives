"""EXPERIMENTAL: the runtime's interact port, prototyped on the SITL's Live without editing metis-agent.

Metis's `#interactive <stage>` is honoured by the REPL and `metisc --run`; Live samples every choice. This port is
attached by the SITL to a member's session (its metispy Repl, as Live steps it) and does what the proposed upstream
hook would (experiments/interactive/README.md, "What the runtime needs"):

- **hold:** in a stage its program marks `#interactive`, when the stage's enabled clauses are the choice, the port
  does not let the sampler draw. It publishes the menu (the events, their weights as her prior, the state the choice
  is about) and reports the member quiet, so the beat ends normally (metispy Watch.step goes quiet on no candidates);
- **one step later:** the runtime puts the menu to the person as a card (sitl/card.py) between beats. Other members
  and her ontology go on meanwhile; the timing rules can fire;
- **fire:** at the next beat, the person's answer is an event of the menu, and the port fires it (kind
  `interactive`), recorded in the trace like any firing. A change to the visible state or enabled options retires the menu and
  its answer before the member can act on it.

A card can select an enabled remedy event. The director's agency rules still decide what the resulting idea can do.
"""
import re
from pathlib import Path


def interactive_stages(program):
    """The stages a program marks `#interactive`, following its includes."""
    seen, out, todo = set(), set(), [Path(program)]
    while todo:
        p = todo.pop()
        if p in seen or not p.exists():
            continue
        seen.add(p)
        text = p.read_text()
        out |= set(re.findall(r'^#interactive\s+(\w+)', text, re.M))
        todo += [(p.parent / inc).resolve() for inc in re.findall(r'^include\s+"([^"]+)"', text, re.M)]
    return out


# A runtime's ports: which a runtime can bind. The choice port needs a person the runtime can reach (a voice, a screen,
# a simulated person); an isolated runtime (goldens, certification, a batch or unattended run) has none.
RUNTIMES = {'interactive': {'choice'}, 'replay': {'choice'}, 'isolated': set()}


def declared(workspace, member):
    """A member's choice port declaration (<member>/choices.yaml): {stage: {rules, when_isolated}}, or {}."""
    import yaml
    f = Path(workspace) / member / 'choices.yaml'
    if not f.exists():
        return {}
    d = yaml.safe_load(f.read_text()) or {}
    if d.get('port') != 'choice':
        raise ValueError('%s: choices.yaml declares port %r, not choice' % (member, d.get('port')))
    return {st: {'rules': list(x.get('rules') or []), 'when_isolated': x.get('when_isolated', 'sample'),
                 'mode': x.get('mode', 'hold')}
            for st, x in (d.get('stages') or {}).items()}


def bind(runtime, decls, attach):
    """Link the members' choice ports to a runtime -> (ports, records). An isolated runtime leaves a port unbound
    (its stages are sampled, as Live does) unless a stage declares `when_isolated: refuse`: then it does not link."""
    if runtime not in RUNTIMES:
        raise ValueError('runtime %r: one of %s' % (runtime, sorted(RUNTIMES)))
    ports, recs = {}, []
    for member, d in sorted(decls.items()):
        if 'choice' in RUNTIMES[runtime]:
            mode = 'async' if any(x.get('mode') == 'async' for x in d.values()) else 'hold'
            ports[member] = attach(member, list(d), sorted({r for x in d.values() for r in x['rules']}), mode)
            recs.append({'choice_port': 'bound', 'member': member, 'stages': sorted(d), 'runtime': runtime, 'mode': mode})
            continue
        refuse = sorted(st for st, x in d.items() if x['when_isolated'] == 'refuse')
        if refuse:
            raise ValueError('link: %s declares choices %s that need a person, and this runtime (%s) cannot reach '
                             'one' % (member, refuse, runtime))
        recs.append({'choice_port': 'unbound', 'member': member, 'stages': sorted(d), 'runtime': runtime,
                     'fallback': 'sample'})
    return ports, recs


class Port:
    def __init__(self, member, repl, stages, show=None, choices=('choose_remedy',)):
        self.member, self.repl, self.stages = member, repl, set(stages)
        self.choices = set(choices)          # the stage's choice rules; its housekeeping (drop_option) is not asked
        self.show = show or ()               # the predicates whose atoms are the choice's context
        self.menu = None                     # the published menu, waiting for an answer
        self.answer = None                   # the chosen event's name, for the next beat
        self.history = []
        self._candidates, self._sample = repl._candidates, repl._sample
        repl._candidates, repl._sample = self.candidates, self.sample

    def _menu_for(self, ws):
        if self.repl.stage not in self.stages:
            return None, []
        options = [(i, w) for i, w in ws if self.repl.events_tbl[i][0] == 'clause'
                   and self.repl.events_tbl[i][2].name.split('[', 1)[0] in self.choices]
        if not options:
            return None, []
        menu = {'member': self.member, 'stage': self.repl.stage,
                'options': [(self.repl.events_tbl[i][2].name, w) for i, w in options],
                'state': sorted(a for a, n in self.repl.counts.items()
                                if n > 0 and a.split('(')[0] in self.show)}
        return menu, options

    def candidates(self):
        ws = self._candidates()
        menu, options = self._menu_for(ws)
        if self.menu is not None and menu != self.menu:
            self.history.append({'stale': self.answer, 'menu': self.menu})
            self.menu = self.answer = None
        if menu is None:
            return ws                         # ordinary events and housekeeping
        self.menu = menu
        return options if self.answer is not None else []

    def sample(self):
        ws = self.candidates()
        if self.answer is None:
            return self._sample()
        name = self.answer
        pick = next(i for i, _ in ws if self.repl.events_tbl[i][2].name == name)
        self.history.append({'menu': self.menu, 'chosen': name})
        self.menu = self.answer = None
        return self.repl._fire(pick, 'interactive', ws)

    def answer_with(self, name):
        """The person's answer (an option's event name), fired at the member's next beat."""
        if self.menu is None or name not in [o for o, _ in self.menu['options']]:
            raise ValueError('not an option of the published menu: %s' % name)
        self.answer = name


class AsyncPort:
    """The choice left to a person without holding (experiments/interactive/async/offer.llp). The port masks the
    stage's choice rules, so the program OFFERS each way (offered(E, K), offer_cause(Q, L)) and goes on. The host turns
    new offers into a card, asserts chosen(E, K) when the person answers, and closes a card whose cause the program
    WITHDREW (withdrawn(Q, L)). Nothing is fired on the person's behalf; the answer is a reading, as consent is."""

    mode = 'async'

    def __init__(self, member, live, stages, show=None, choices=('choose_remedy',)):
        self.member, self.live, self.stages, self.choices = member, live, set(stages), set(choices)
        self.repl = live.agents.agents[member].repl
        self.show = show or ()
        self.cards = {}                       # id -> {'options': [(deed, class)], 'cause': (Q, L), 'state': [...]}
        self.carded = set()                   # offered atoms already on a card
        self.n = 0
        self._candidates = self.repl._candidates
        self.repl._candidates = self.candidates
        self.menu = self.answer = None        # (the hold port's interface: never held)

    def candidates(self):
        ws = self._candidates()
        if self.repl.stage not in self.stages:
            return ws
        return [(i, w) for i, w in ws if not (self.repl.events_tbl[i][0] == 'clause'
                and self.repl.events_tbl[i][2].name.split('[', 1)[0] in self.choices)]

    def bind(self):
        self.live.take(self.member, ['+person_chooses 1'], by='world')

    def _atoms(self, pred):
        out = []
        for a, n in self.repl.counts.items():
            if n > 0 and a.startswith(pred + '('):
                out += [tuple(x.strip() for x in a[len(pred) + 1:-1].split(','))] * n
        return out

    def new_cards(self):
        """The offers not yet on a card, grouped by their cause -> [card]."""
        offers = [o for o in sorted(set(self._atoms('offered'))) if o not in self.carded]
        if not offers:
            return []
        causes = sorted(set(self._atoms('offer_cause')) - {c['cause'] for c in self.cards.values()})
        cause = causes[0] if causes else None
        self.n += 1
        cid = 'offer-%d' % self.n
        state = sorted(a for a, n in self.repl.counts.items() if n > 0 and a.split('(')[0] in self.show)
        self.cards[cid] = {'options': offers, 'cause': cause, 'state': state}
        self.carded |= set(offers)
        return [dict(self.cards[cid], id=cid)]

    def withdrawn(self):
        """The cards whose cause the program withdrew -> [(id, cause)]; their offers are taken back."""
        out = []
        for q, l in sorted(set(self._atoms('withdrawn'))):
            back = ['-withdrawn(%s,%s) %d' % (q, l, self._atoms('withdrawn').count((q, l)))]
            for cid, c in list(self.cards.items()):
                if c['cause'] == (q, l):
                    back += self._close(cid)
                    out.append((cid, (q, l)))
            self.live.take(self.member, back, by='world')
        return out

    def _close(self, cid):
        c = self.cards.pop(cid)
        have = self._atoms('offered')
        back = ['-offered(%s,%s) 1' % o for o in c['options'] if o in have]
        if c['cause'] and c['cause'] in self._atoms('offer_cause'):
            back.append('-offer_cause(%s,%s) %d' % (c['cause'][0], c['cause'][1],
                                                    self._atoms('offer_cause').count(c['cause'])))
        return back

    def choose(self, cid, option):
        """The person chose an option of the card: chosen(E, K) is asserted; the card's other offers are passed over."""
        c = self.cards[cid]
        e, k = option
        if option not in c['options']:
            raise ValueError('not an option of card %s: %s' % (cid, option))
        rest = dict(c, options=[o for o in c['options'] if o != option])
        self.cards[cid] = rest
        back = self._close(cid)
        self.live.take(self.member, ['+chosen(%s,%s) 1' % (e, k)] + back, by='world')

    def decline(self, cid):
        self.live.take(self.member, self._close(cid), by='world')
