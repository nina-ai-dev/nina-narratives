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
