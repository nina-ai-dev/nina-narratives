"""The ontology's weight ports, bound: its base, and the notched overlay where one is given.

The ontology declares two weight ports: `w_attend(class, draw)` (attention: which of two is before them) and
`w_remedy(deed, class)` (remedy/remedy.llp: which of the ways of helping with
a cause this household takes). A served program with an unbound port is refused, so every server of the ontology
binds it: the metis shell through this plugin (`#plugin` in each sim world), the SITL's runtime host
(sitl/nina_world/host.py), and the ontology's standalone simulation checks.

    base      1.0 for every (deed, class): no preference, every way equally likely
    overlay   NINA_NOTCH=<file> (sitl/notch.py's output, Metis's overlay row format {"rows": [{port, args, notched}]})
"""
import json
import os
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from pathlib import Path


def table(path=None):
    path = path or os.environ.get('NINA_NOTCH')
    if not path or not os.path.exists(path):
        return {}
    with open(path) as source:
        rows = json.load(source).get('rows') or []
    return {(r['port'], tuple(r['args'])): float(r['notched']) for r in rows}


def remedy(overlay):
    def w(args, counts):
        return overlay.get(('w_remedy', tuple(str(a) for a in args[:2])), 1.0)
    return w


# w_attend(class, draw): how much a thing deserves to be before them, by how it was drawn. A design base, not a
# measurement (nothing here is inferred from the stories): what calls by itself highest, a person's touch or word next,
# what she said or showed herself least. Her host prices it from each plugin's port and the person's preferences.
ATTEND = {'rang': 0.9, 'touched': 0.8, 'named': 0.8, 'told': 0.3, 'shown': 0.3}


def attend(overlay):
    def w(args, counts):
        key = tuple(str(a) for a in args[:2])
        return overlay.get(('w_attend', key), ATTEND.get(key[1] if len(key) > 1 else '', 0.5))
    return w


class Weights:
    def __init__(self, case=None):
        self.overlay = table()

    def bind(self, reg):
        reg.weight('w_remedy', remedy(self.overlay))
        reg.weight('w_attend', attend(self.overlay))

    # a port plugin's other faces: the ontology's weights have no env of their own
    def tick(self, counts):
        return []

    def on_event(self, name, args):
        pass

    def snapshot(self):
        return None

    def restore(self, snap):
        pass


def make(case=None):
    return Weights(case)


@lru_cache(maxsize=None)
def _program(path):
    from metis.kernel.artifact import served_doc
    doc, _, _ = served_doc(path)
    return doc.catalog.ground({}), doc.ports


@lru_cache(maxsize=None)
def _events(path):
    from metis.kernel.refsample import canonical_events
    return canonical_events(_program(path)[0])


def sample(path, state, *, seed=1, steps=200):
    """Run a standalone ontology beat with the same priced choices as the SITL."""
    from metis.kernel import refsample
    from metis.lang.compiler import PortPricer

    path = Path(path).resolve()
    base, ports = _program(path)
    program = replace(base, init=dict(state))
    # The canonical event order depends only on the world's stages and links, never on its init, yet the pricer, the
    # run and this function each sort every ground event again (0.5 s a call on the whole ontology, 83% of a case):
    # with security and pursuit composed in, gen.py outran CI's 150 minutes (2026-12-11). Computed once a world.
    events, own = _events(path), refsample.canonical_events
    refsample.canonical_events = lambda p: (events if p.stages is base.stages and p.links is base.links else own(p))
    try:
        policy = PortPricer(ports, {'w_remedy': remedy(table()), 'w_attend': attend(table())}).policy(program, canonical=True)
        trace, (stage, after) = refsample.run_trace(program, steps, seed, policy=policy)
    finally:
        refsample.canonical_events = own
    if stage != refsample.DONE:
        raise RuntimeError(f'{path}: not quiet after {steps} steps')
    return [events[i][2].name for i in trace], Counter(dict(after))
