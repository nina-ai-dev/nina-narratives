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
    """Publish reading-scoped offers while the member keeps reasoning."""

    mode = 'async'

    def __init__(self, member, live, stages, show=None, choices=('choose_remedy',)):
        self.member, self.live, self.stages, self.choices = member, live, set(stages), set(choices)
        self.repl = live.agents.agents[member].repl
        self.show = show or ()
        self.cards = {}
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

    def _take(self, lines):
        if lines and not self.live.take(self.member, lines, by='world'):
            raise RuntimeError(f'{self.member}: the choice port could not update the director')

    def bind(self):
        self._take(['+person_chooses 1'])

    def _atoms(self, pred):
        return {tuple(atom[len(pred) + 1:-1].split(',')): n for atom, n in self.repl.counts.items()
                if n > 0 and atom.startswith(pred + '(')}

    def new_cards(self):
        """Keep the original menu for each open reading. Allocate a new ID when it next opens."""
        open_causes = {c['cause'] for c in self.cards.values()}
        groups = {}
        for deed, cls, q, level in self._atoms('offered'):
            if (q, level) not in open_causes:
                groups.setdefault((q, level), []).append((deed, cls))

        state = sorted(a for a, n in self.repl.counts.items() if n > 0 and a.split('(')[0] in self.show)
        for cause, options in sorted(groups.items()):
            self.n += 1
            cid = f'{self.member}:offer-{self.n}'
            self.cards[cid] = {'id': cid, 'options': sorted(options), 'cause': cause, 'state': state}

    def notice_ends(self, classes):
        self._take([f'+offer_ended({cls}) 1' for cls in sorted(classes)])

    def withdrawn(self):
        """Close the old card when its reading or one of its supporting occurrences changes."""
        changed = self._atoms('withdrawn')
        endings = self._atoms('withdrawn_end')
        back = ['-withdrawn(%s,%s) %d' % (*cause, n) for cause, n in sorted(changed.items())]
        back += ['-withdrawn_end(%s,%s,%s) %d' % (*cause, n) for cause, n in sorted(endings.items())]
        self._take(back)
        ended_by_scope = {}
        for q, level, cls in sorted(endings):
            ended_by_scope.setdefault((q, level), []).append(cls)
        out = [(cid, c['cause'], [] if c['cause'] in changed else ended_by_scope[c['cause']])
               for cid, c in self.cards.items() if c['cause'] in changed or c['cause'] in ended_by_scope]
        for cid, _, _ in out:
            del self.cards[cid]
        return out

    def current(self, cid, levels):
        card = self.cards.get(cid)
        if not card:
            return False
        q, level = card['cause']
        if levels.get(q) != level or card['cause'] in self._atoms('withdrawn'):
            return False
        ended = self._atoms('offer_ended')
        return not any((s[-1],) in ended for s in self._atoms('offer_support') if s[2:4] == card['cause'])

    def choose(self, cid, option, levels):
        card = self.cards.get(cid)
        if card is None or option not in card['options']:
            return False
        q, level = card['cause']
        key = (*option, q, level)
        offers = self._atoms('offered')
        support = {s: n for s, n in self._atoms('offer_support').items() if s[2:4] == card['cause']}
        ended = self._atoms('offer_ended')
        if (key not in offers or levels.get(q, level) != level or card['cause'] in self._atoms('withdrawn')
                or any((s[-1],) in ended for s in support)):
            return False
        back = []
        for o, n in sorted(offers.items()):
            if o[2:] == card['cause']:
                surplus = n - (o == key)
                if surplus:
                    back.append('-offered(%s,%s,%s,%s) %d' % (*o, surplus))
        back += ['-offer_support(%s,%s,%s,%s,%s) %d' % (*s, n) for s, n in sorted(support.items())]
        self._take(['+chosen(%s,%s,%s,%s) 1' % key, *back])
        del self.cards[cid]
        return True

    def clear_unused_answers(self):
        """Reply and end readings last one director tick."""
        back = ['-chosen(%s,%s,%s,%s) %d' % (*o, n) for o, n in sorted(self._atoms('chosen').items())]
        back += ['-offer_ended(%s) %d' % (*o, n) for o, n in sorted(self._atoms('offer_ended').items())]
        self._take(back)
