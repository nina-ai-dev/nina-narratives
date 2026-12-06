"""What each domain's verbs are in the ontology's terms: its own bridge.yaml (beside its intent.yaml), or, until it is
ported, its entry in skills.yaml. Never both: one of them would be wrong. Every reader of them uses this, and ontolink
(metis-agent go/pkg/ontolink) has the same rule."""
import re
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SHARED = {'what'}   # the names a frame may fill her own proposals' slots from (PORTING.md)


def words(path):
    """A YAML file with every scalar as it is written: a plain ON or OFF is a verb here, never a boolean."""
    return yaml.load(Path(path).read_text(), Loader=yaml.BaseLoader)


def of(devices=HERE.parent / 'devices'):
    """{domain: its bridge}, of the domains that have one."""
    return {p.parent.name: words(p) for p in sorted(Path(devices).glob('*/bridge.yaml'))}


def skills(devices=HERE.parent / 'devices', file=HERE / 'skills.yaml'):
    """{domain: `reads` | `replays` | {verb: [deed, class] | `reads`}}: skills.yaml's form, whichever says it."""
    out = words(file) if Path(file).is_file() else {}
    for dom, b in of(devices).items():
        if dom in out:
            raise ValueError('%s has a bridge.yaml and an entry in skills.yaml: one of them would be wrong' % dom)
        out[dom] = b['kind'] if b.get('kind') else {
            **{v: [o['deed'], o['class']] for v, o in (b.get('offers') or {}).items()},
            **{v: 'reads' for v in b.get('own') or {}}}
    return out


def check(dom, b, folder, got, classes, preds, qualities, spheres, speaks):
    """What is wrong with a bridge. got: the ontology's tables (check.py's extents)."""
    why, binds, hints = [], {m for m, in got['binds']}, {m for m, in got['hints']}
    d, intent = words(Path(folder) / 'domain.yaml'), words(Path(folder) / 'intent.yaml')
    verbs, slots = {v['verb'] for v in intent['verbs']}, set(intent.get('slots') or {})
    offers, own = b.get('offers') or {}, b.get('own') or {}
    if b.get('ontology') != speaks:
        why.append('it speaks %s, this is %s' % (b.get('ontology'), speaks))
    if b.get('domain') != dom:
        why.append('it says it is %s' % b.get('domain'))
    if b.get('kind') not in (None, 'reads', 'replays') or b.get('kind') and (offers or own):
        why.append('kind %s: reads or replays, and then it offers nothing and owns nothing' % b.get('kind'))
    usable = set()
    for name, c in (b.get('concepts') or {}).items():
        if c['class'] not in classes or c['match'] not in binds | hints:
            why.append('concept %s: %s of %s' % (name, c['match'], c['class']))
        elif c['match'] in binds:
            usable.add(c['class'])
    seen = {}
    for v, o in offers.items():
        dk, key = (o['deed'], o['class']), (o['deed'], o['class'], tuple(sorted((o.get('where') or {}).items())))
        if dk not in got['applying'] or dk not in got['milding'] and dk not in got['lastingly']:
            why.append('%s: %s %s does not apply, or is not marked' % ((v,) + dk))
        if o['class'] not in usable:
            why.append('%s: no concept of it is %s (exactly, or wholly under it)' % (v, o['class']))
        if o.get('hers') == 'false':  # never her own proposal's verb: nothing has to tell it from another (ontolink)
            continue
        if key in seen:
            why.append('%s and %s are one deed, and no where tells them apart' % (seen[key], v))
        seen[key] = v
    default, many = {}, {}
    for v, o in offers.items():
        dk = (o['deed'], o['class'])
        for flag in ('default', 'hers'):
            if o.get(flag) not in (None, 'true', 'false'):
                why.append('%s: %s is true or false' % (v, flag))
        for slot, name in (o.get('takes') or {}).items():
            if name not in SHARED or slot not in slots:
                why.append('%s: takes %s: %s fills a slot of the domain from a shared name (%s)' % (v, slot, name, ', '.join(sorted(SHARED))))
        if o.get('hers') != 'false':
            many.setdefault(dk, []).append(v)
        if o.get('default') == 'true':
            if o.get('where') or o.get('hers') == 'false' or dk in default:
                why.append('%s: a default has no where, is hers, and is the only one for its deed' % v)
            default[dk] = v
    for dk, vs in many.items():   # several verbs for one of her proposals: each says where, or is the default
        why += ['%s: no where, and not the default of %s %s: her proposal could never mean it' % ((v,) + dk)
                for v in vs if len(vs) > 1 and not offers[v].get('where') and default.get(dk) != v]
    if not b.get('kind') and set(offers) | set(own) != verbs or set(offers) & set(own):
        why.append('its verbs are %s, the bridge has %s' % (sorted(verbs), sorted(list(offers) + list(own))))
    why += ['own %s: effects: state, or it is a deed' % v for v, o in own.items() if o.get('effects') != 'state']
    reads = {x.get('port') for x in (d.get('beliefs') or {}).values() if isinstance(x, dict)}
    for port, o in (b.get('observes') or {}).items():
        if port not in reads:
            why.append('observes %s: the domain does not read that port (it reads %s)' % (port, sorted(reads)))
        if o.get('quality') not in qualities or o.get('sphere') not in spheres:
            why.append('observes %s: %s %s is no quality and sphere of hers' % (port, o.get('quality'), o.get('sphere')))
        elif o.get('level') not in ('low', 'high'):   # out_cold: true is LOW; left out, frost would be told as heat
            why.append('observes %s: level says what a true reading means, low or high' % port)
        elif port in ('on', 'unit_on', 'light_on', 'tv_on', 'reachable'):
            why.append('observes %s: a device\'s own state is no measure of a quality' % port)
    for r, m in (b.get('reports') or {}).items():
        for a in (m.get('edges') or []) + (m.get('readings') or []):
            if a.split('(')[0] not in preds:
                why.append('report %s: %s is no atom of hers' % (r, a))
    return why


def names(source, kind):
    """The members of a type of the ontology, from its source."""
    m = re.search(r'type %s \{([^}]*)\}' % kind, source)
    return set(re.sub(r'%.*', '', m.group(1)).split()) if m else set()
