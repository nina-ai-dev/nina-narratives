"""A slot whose values are a closed set is declared as an enum (nina-controller, 2026-12-13): her voice sees the choices
and fills them on the first call. On Pascal the person said "remove all of them, every one of them" and her voice left
the agenda's `scope` out, a free string whose guidance said "one" or "all"; asked again, she asked the person again.

closed(intent) names each string slot whose guidance lists fixed values: the slot's own clause (`k` is / keeps / are
...), parentheses aside, ending in a list of bare names ("one of calm, wake, sleep"; ": light, fan, switch") or giving
quoted single words joined by or ("one" or "all"). A list that stays open ("or what the person said", "unless the
person names another") is not closed: such a slot stays a string.
"""
import glob
import os
import re

import yaml

NAME = r'[a-z][a-z_]*'
LIST = r'%s(?:\s*,\s*(?:or\s+)?%s)+' % (NAME, NAME)
BARE = re.compile(r'(?:\bone of:?|:)\s*(%s)\s*\.?\s*$' % LIST, re.I)
QUOTED = re.compile(r'"(%s)"(?:\s*,\s*"%s")*\s*,?\s*or\s+"(%s)"' % (NAME, NAME, NAME))
OPEN = re.compile(r"(?i)\bor what the person said|\bthe person's (?:own )?word|\bunless\b|\bor another\b|\bthe days named\b")


def _unbracketed(text):
    while True:
        t = re.sub(r'\([^()]*\)', '', text)
        if t == text:
            return t
        text = t


def clauses(guidance, slot):
    """The clauses of the guidance whose subject is the slot (`slot` is / keeps / are ...), parentheses aside."""
    g = _unbracketed(' '.join((guidance or '').split()))
    out = []
    for c in re.split(r'(?<=\.)\s+|;\s*', g):
        m = re.search(r'`%s`\s+(?:is|keeps|are)\b' % re.escape(slot), c)
        if m:
            out.append(c[m.start():].strip())
    return out


def listed(clause):
    """The fixed values a clause gives, or [] when it gives none or leaves the set open."""
    if OPEN.search(clause):
        return []
    m = BARE.search(clause)
    if m:
        return [v for v in re.split(r'\s*,\s*(?:or\s+)?', m.group(1).strip()) if v]
    m = QUOTED.search(clause)
    if m:
        return re.findall(r'"(%s)"' % NAME, m.group(0))
    return []


def closed(intent):
    """{slot: values} for each string slot whose guidance lists a closed set: each should be an enum."""
    out = {}
    for k, ty in (intent.get('slots') or {}).items():
        k = {True: 'on', False: 'off'}.get(k, k) if isinstance(k, bool) else str(k)   # YAML 1.1 reads a slot `on` as true
        if ty != 'string':
            continue
        for c in clauses(intent.get('guidance'), k):
            vs = listed(c)
            if len(vs) >= 2:
                out[k] = vs
                break
    return out



RULE = re.compile(r'^\s*([a-z_]\w*)\s*(?:\[[^\]]*\])?\s*:(?!:).*-o', re.M)


def rules(folder):
    """The names of the rules in a domain's folder (its .llp programs)."""
    out = set()
    for f in glob.glob(os.path.join(folder, '*.llp')):
        with open(f) as fh:
            out |= set(RULE.findall(fh.read()))
    return out


def asks_wrong(intent, names):
    """What is wrong with a card's asks: {rule: slot} (the rules that ask the person for a slot, nina-live core
    askedAgain): each a rule of the domain (names), each slot one of the card's."""
    have = {str(k) for k in (intent.get('slots') or {})}
    out = []
    for rule, slot in (intent.get('asks') or {}).items():
        if rule not in names:
            out.append('%s: no such rule in the domain' % rule)
        if slot not in have:
            out.append('%s asks for %s: not a slot of the card' % (rule, slot))
    return out


def check_asks(path):
    with open(path) as f:
        return asks_wrong(yaml.safe_load(f) or {}, rules(os.path.dirname(os.path.realpath(path))))


def intents(root):
    """Every intent.yaml the catalog composes or ships (its devices, workspaces, the SITL's home loop and its
    plugins), and the plugins and the household's image checked out beside it; one path per file (devices/ links
    the plugins')."""
    seen, out = set(), []
    pats = ['devices/*/intent.yaml', 'workspaces/*/domains/*/intent.yaml', 'sitl/*/intent.yaml', 'plugins/*/intent.yaml',
            '../nina-*-plugin/domains/*/intent.yaml', '../nina-household-plugin/image/domains/*/intent.yaml']
    for p in pats:
        for f in sorted(glob.glob(os.path.join(root, p))):
            r = os.path.realpath(f)
            if os.path.isfile(r) and r not in seen:
                seen.add(r)
                out.append(f)
    return out


def check(path):
    with open(path) as f:
        return closed(yaml.safe_load(f) or {})


if __name__ == '__main__':
    import sys
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    bad = 0
    for p in intents(root):
        for k, vs in check(p).items():
            bad += 1
            print('%s: %s is a closed set (%s): declare it {enum: [%s]}' % (os.path.relpath(p, root), k, ', '.join(vs), ', '.join(vs)))
        for w in check_asks(p):
            bad += 1
            print('%s: asks: %s' % (os.path.relpath(p, root), w))
    sys.exit(1 if bad else 0)
