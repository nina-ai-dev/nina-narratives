"""The ontology's weight ports, bound: its base, and the notched overlay where one is given.

The ontology declares one weight port, `w_remedy(deed, class)` (remedy/remedy.llp: which of the ways of helping with
a cause this household takes). A served program with an unbound port is refused, so every server of the ontology
binds it: the metis shell through this plugin (`#plugin` in each sim world), the SITL's runtime host
(sitl/nina_world/host.py) and, in deployment, nina-live's host, all reading the same overlay file.

    base      1.0 for every (deed, class): no preference, every way equally likely
    overlay   NINA_NOTCH=<file> (sitl/notch.py's output, Metis's overlay row format {"rows": [{port, args, notched}]})
"""
import json
import os


def table(path=None):
    path = path or os.environ.get('NINA_NOTCH')
    if not path or not os.path.exists(path):
        return {}
    rows = json.load(open(path)).get('rows') or []
    return {(r['port'], tuple(r['args'])): float(r['notched']) for r in rows}


def remedy(overlay):
    def w(args, counts):
        return overlay.get(('w_remedy', tuple(str(a) for a in args[:2])), 1.0)
    return w


class Weights:
    def __init__(self, case=None):
        self.overlay = table()

    def bind(self, reg):
        reg.weight('w_remedy', remedy(self.overlay))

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
