#!/usr/bin/env python3
"""What each domain is in her ontology's terms: its port (port/port.llp says what one is), read from its rows.

  ontology/ports.py --write [FOLDER...]   port.llp -> port.rows, by `metisc --rows` ($METISC); every domain here by default
  ontology/ports.py --check [FOLDER...]   exit 1 when a port.rows is not its port.llp's, or a port does not fit its domain

With no folder, her own port too: port/her.llp -> port/her.rows, what her host reads of her words (a span's minutes,
what a deed shows within, her nameless members), never from her sources (s-30d5fdc4 X2). It is no plugin's: written
and compared, and nothing of a domain is checked against it.

A domain's folder has port.llp (written by hand, checked by the compiler against her classes, deeds and qualities),
port.rows (generated; what her host and these tools read) and intent.yaml. The tools of a plugin's own module that its
host calls (readings, told) are in host.yaml. metis-runtime pkg/ontolink reads the same three."""
import os
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def words(path):
    """A YAML file with every scalar as it is written: a plain ON or OFF is a verb here, never a boolean."""
    return yaml.load(Path(path).read_text(), Loader=yaml.BaseLoader)


def verbs_of(folder):
    """The domain's verbs as its card spells them; None for a member with no card (its rules' own commands)."""
    f = Path(folder) / 'intent.yaml'
    return [v['verb'] for v in words(f)['verbs']] if f.is_file() else None


def rows(text):
    """{predicate: its rows}, in the order the port names what each is about (the rows come sorted; a reader that takes
    the first that fits takes the first written). A row over members yet to come (`*type`) stands for every member of
    the type: is_a's (`*ha_fan airing`) say what class of hers each of the plugin's device types is, and a cell `*t`
    elsewhere is read as that class (its own is_a, else its parent's; none is an error). A row whose first cell is
    such a member says nothing of a verb, a notion or a sensor, and is left out. `W 2` (a cell `=i`) is read too."""
    lines = [x for x in text.splitlines() if not x.startswith('#')]
    if not lines or lines[0] not in ('W 1', 'W 2'):
        raise ValueError('no port: its first line is not `W 1` (metisc --rows)')
    out, pred, at, parent, isa = {}, None, {}, {}, {}
    for line in lines[1:]:
        kind, *rest = line.split()
        if kind == 'T':
            if len(rest) > 1 and rest[1] != '-':
                parent[rest[0]] = rest[1]
            for c in rest[3:]:
                at.setdefault(c, len(at))
        elif kind == 'H':
            pred = out.setdefault(rest[0], [])
            name = rest[0]
        elif kind == 'h' and name == 'is_a' and rest[0].startswith('*'):
            t = rest[0][1:]
            if isa.get(t, rest[1]) != rest[1]:
                raise ValueError('is_a: a %s is both %s and %s: her ontology asks for one' % (t, isa[t], rest[1]))
            isa[t] = rest[1]
        elif kind == 'h' and not rest[0].startswith('*'):
            pred.append(tuple(rest))

    def above(t):
        while t:
            yield t
            t = parent.get(t)

    def klass(c):
        for t in above(c[1:]):
            if t in isa:
                return isa[t]
        raise ValueError('no class of hers for the members of %s: is_a says nothing of them' % c[1:])

    def kinds_below(c):
        """A base with no class of its own whose kinds each have one (a verb over several kinds of device, spec 21
        §4): its rows are its kinds' rows, said again; read, they are each kind's (metis-runtime ontolink Kinds)."""
        t = c[1:]
        return not any(x in isa for x in above(t)) and any(t in above(k) for k in isa)

    for p in out:
        out[p] = [r for r in out[p] if not any(c.startswith('*') and kinds_below(c) for c in r)]

    def cell(r, i, c):
        if c.startswith('='):
            return cell(r, int(c[1:]), r[int(c[1:])])
        return klass(c) if c.startswith('*') else c

    out = {p: [tuple(cell(r, i, c) for i, c in enumerate(r)) for r in rs] for p, rs in out.items()}
    return {p: sorted(r, key=lambda x: at.get(x[0], 0)) for p, r in out.items()}   # stable: else as they came


def read(folder):
    """A domain's port: {domain, offers: {VERB: {deed, class, where, default, hers, takes, cmd, fired, approval_scope,
    by, reaches}}, own: {VERB: {effects, cmd, toward, reads, hosted}}, reports, noted, concepts, observes, values, signs,
    provides, kind, readings, told}. `tells`: each sensor's ways of telling her world (one is right).
    A port written before a row was in her vocabulary has none of it."""
    folder = Path(folder)
    got = rows((folder / 'port.rows').read_text())
    spelt = {v.lower(): v for v in verbs_of(folder) or ()}
    at = lambda v: spelt.get(v, v)  # noqa: E731
    b = {'domain': folder.name, 'offers': {}, 'own': {}, 'reports': {}, 'noted': {}, 'concepts': {}, 'observes': {},
         'values': {}, 'signs': {}, 'provides': {}, 'tells': {}}
    got = {**{p: [] for p in ('by', 'reads', 'hosted', 'reaches', 'reads_as', 'signs', 'provides')}, **got}
    offers, own, reports = b['offers'], b['own'], b['reports']
    for v, d, k in got['does']:   # a verb over several kinds of device has a deed on a class for each kind
        o = offers.setdefault(at(v), {'deed': d, 'class': k})
        if [d, k] != [o['deed'], o['class']] or 'kinds' in o:
            kinds = o.setdefault('kinds', [[o['deed'], o['class']]] if o['class'] is not None else [])
            if [d, k] not in kinds:
                kinds.append([d, k])
            o['deed'] = d if all(x[0] == d for x in kinds) else None
            o['class'] = None   # the called device's kind says which, never one for all
    for v, in got['passes']:
        own[at(v)] = {'effects': 'state'}
    if got['replays']:
        b['kind'] = 'replays'
    for v, slot, x in got['told_by']:
        offers[at(v)].setdefault('where', {})[slot] = '*' if x == 'any' else x
    for v, in got['usual']:
        offers[at(v)]['default'] = True
    for v, in got['persons']:
        offers[at(v)]['hers'] = False
    for v, slot, name in got['filled']:
        offers[at(v)].setdefault('takes', {})[slot] = name
    for v, c in got['runs']:
        (offers.get(at(v)) or own[at(v)])['cmd'] = c
    for v, c in got['fired_by']:
        offers[at(v)].setdefault('fired', []).append(c)
    for v, *scope in got['approved_for']:
        offers[at(v)]['approval_scope'] = scope
    for v, w in got['drafts']:
        own[at(v)]['toward'] = at(w)
    for v, slot, x in got['by']:
        offers[at(v)].setdefault('by', {})[slot] = x
    for v, part in got['reaches']:
        offers[at(v)].setdefault('reaches', []).append(part)
    for v, k in got['reads']:
        own[at(v)]['reads'] = k
    for v, in got['hosted']:
        own[at(v)]['hosted'] = True
    for r, in got['reports']:
        reports[r] = {}
    for r, slot in got['gives']:
        reports[r].setdefault('frame', []).append(slot)
    for pred, key in (('raises', 'edges'), ('shows', 'readings')):
        for r, e, k in got[pred]:
            reports[r].setdefault(key, []).append('%s(%s)' % (e, k))
    for r, d, k in got['proposes']:
        reports[r]['idea'] = [d, k]
    for r, d, k in got['happened']:
        reports[r]['noted'] = [d, k]
    for r, in got['opens_wait']:
        reports[r]['waits'] = True
    for c, d, k in got['notes']:
        b['noted'][c] = [d, k]
    for n, m, k in got['stands_for']:
        b['concepts'][n] = {'match': m, 'class': k}
    for s, q, sphere, level in got['measures']:
        b['observes'][s] = {'quality': q, 'sphere': sphere, 'level': level}
        b['tells'].setdefault(s, []).append('measures')
    for s, q, sphere in got['reads_as']:
        b['values'][s] = {'quality': q, 'sphere': sphere}
        b['tells'].setdefault(s, []).append('reads_as')
    for s, k in got['signs']:
        b['signs'][s] = k
        b['tells'].setdefault(s, []).append('signs')
    for skill, k in got['provides']:
        b['provides'].setdefault(skill, []).append(k)
    if (folder / 'host.yaml').is_file():
        b.update(words(folder / 'host.yaml'))
    return b


def of(devices=ROOT / 'devices'):
    """{domain: its port}, of the domains that have one."""
    return {p.parent.name: read(p.parent) for p in sorted(Path(devices).glob('*/port.rows'))}


def skills(devices=ROOT / 'devices'):
    """{domain: `replays` | {verb: [deed, class] | `reads`}}."""
    return {dom: b['kind'] if b.get('kind') else {**{v: [o['deed'], o['class']] for v, o in b['offers'].items()},
                                                  **{v: 'reads' for v in b['own']}}
            for dom, b in of(devices).items()}


def check(b, folder):
    """What is wrong with a port that the compiler cannot see: its card's verbs and its rules' ports are other files,
    and which of several verbs her own proposal means is a question about all of them together."""
    why, verbs, offers = [], verbs_of(folder), b['offers']
    said = set(offers) | set(b['own'])
    if verbs is not None and not b.get('kind') and said != set(verbs):
        why.append('its card has %s, its port %s' % (sorted(set(verbs) - said), sorted(said - set(verbs))))
    many = {}
    for v, o in offers.items():
        if o.get('hers', True):
            many.setdefault((o['deed'], o['class']), []).append(v)
        if o.get('default') and (o.get('where') or not o.get('hers', True)):
            why.append('%s: the usual one is hers, and has nothing that tells it apart' % v)
    for dk, vs in many.items():
        if len(vs) > 1:
            why += ['%s: nothing tells it apart, and it is not the usual one to %s %s: her proposal could never mean it'
                    % ((v,) + dk) for v in vs if not offers[v].get('where') and not offers[v].get('default')]
            told = [tuple(sorted((offers[v].get('where') or {}).items())) for v in vs]
            why += ['%s: told by the same as another' % v for v, t in zip(vs, told) if told.count(t) > 1]
    if b['observes'] and (Path(folder) / 'domain.yaml').is_file():   # an adapter has no domain: its carriers, below
        d = words(Path(folder) / 'domain.yaml')
        reads = {x.get('port') for x in (d.get('beliefs') or {}).values() if isinstance(x, dict)}
        why += ['%s measures something, and the domain does not read that port (it reads %s)' % (p, sorted(reads))
                for p in b['observes'] if p not in reads]
        why += ["%s: a device's own state is no measure of a quality" % p
                for p in b['observes'] if p in ('on', 'unit_on', 'light_on', 'tv_on', 'reachable')]
    return why + adapter(b, folder)


def adapter(b, folder):
    """What an adapter's rows say that the compiler cannot check: a tool's argument that tells verbs apart, a tool her
    host calls, a sensor's one way of telling her world, and her skills it provides (provides.yaml)."""
    why, offers, own = [], b['offers'], b.get('own') or {}
    tools = {}
    for v, o in offers.items():
        if o.get('by') and not o.get('cmd'):
            why.append('%s: says its command\'s %s, and runs no command' % (v, ', '.join(sorted(o['by']))))
        if o.get('cmd'):
            tools.setdefault(o['cmd'], []).append(v)
    for c, vs in sorted(tools.items()):
        if len(vs) < 2 or not any(offers[v].get('by') for v in vs):
            continue
        why += ['%s: shares %s with %s, and no value of its argument tells it apart' % (v, c, ', '.join(sorted(set(vs) - {v})))
                for v in vs if not offers[v].get('by')]
        said = [tuple(sorted(offers[v].get('by', {}).items())) for v in vs]
        why += ['%s: %s\'s argument says the same for it as for another' % (v, c) for v, t in zip(vs, said)
                if t and said.count(t) > 1]
    hosts = {(words(Path(folder) / 'host.yaml').get(k) or {}).get('tool') for k in ('readings', 'told')} - {None} \
        if (Path(folder) / 'host.yaml').is_file() else set()
    for v, o in sorted(own.items()):
        if o.get('hosted') and o.get('reads'):
            why.append('%s: her host calls it, and her tasks read %s with it: one or the other' % (v, o['reads']))
        if o.get('hosted') and (o.get('cmd') or v) not in hosts:
            why.append('%s: her host calls it, and its host.yaml names no such tool (%s)' % (v, sorted(hosts) or 'none'))
    why += ['%s: tells her world in %d ways (%s): one' % (s, len(w), ', '.join(w)) for s, w in sorted((b.get('tells') or {}).items())
            if len(w) > 1]
    fed = dict(b.get('values') or {})   # what reaches her world by a carrier: a value, and a true reading of no domain's
    if not (Path(folder) / 'domain.yaml').is_file():
        fed.update(b.get('observes') or {})
    if fed or b.get('provides'):
        sys.path.insert(0, str(HERE))
        import providers
        o = providers.ontology(str(HERE))
        why += ['%s: %s %s has no way into her world yet (provides.yaml carriers)' % (s, r['quality'], r['sphere'])
                for s, r in sorted(fed.items()) if (r['quality'], r['sphere']) not in o['carriers']]
        for skill, ks in sorted(b['provides'].items()):
            mine = (o['skills'].get(skill) or {}).get('classes')
            if mine is None:
                why.append('%s: not one of her skills (provides.yaml: %s)' % (skill, ', '.join(sorted(o['skills']))))
                continue
            why += ['%s: %s is not that skill\'s (%s)' % (skill, k, ', '.join(mine)) for k in ks
                    if not ({k} | o['above'].get(k, set())) & set(mine)]
    return why


HER = HERE / 'port' / 'her.llp'


def compiled(folder, llp=None):
    """port.llp's rows (or llp's), or a ValueError with what the compiler says."""
    r = subprocess.run([os.environ.get('METISC', 'metisc'), '--rows', str(llp or Path(folder) / 'port.llp')], text=True,
                       capture_output=True, env={**os.environ, 'METIS_HOME': str(ROOT)})
    if r.returncode:
        raise ValueError('; '.join(x for x in r.stderr.splitlines() if not x.startswith('warning')))
    return r.stdout


def everywhere():
    """Every folder here with a port of its own (a link to one is that one's)."""
    return sorted(p.parent for p in ROOT.rglob('port.llp') if not p.is_symlink() and 'build' not in p.parts
                  and p.parent != HERE / 'port')


def main(args):
    if not args or args[0] not in ('--write', '--check'):
        sys.exit(__doc__)
    folders, bad = [Path(a) for a in args[1:]] or everywhere(), 0
    for f in folders:
        try:
            now = compiled(f)
            if args[0] == '--write':
                (f / 'port.rows').write_text(now)
            why = check(read(f), f)
            if (f / 'port.rows').read_text() != now:
                why.insert(0, 'port.rows is not its port.llp: ontology/ports.py --write')
        except (ValueError, OSError) as e:
            why = [str(e)]
        bad += bool(why)
        print('%-28s %s' % (f.name, '; '.join(why) or 'ok'))
    if not args[1:]:
        bad += her(args[0] == '--write')
    sys.exit(1 if bad else 0)


def her(write):
    """Her own port's rows: written, or compared with port/her.rows. → 1 when they differ or do not compile."""
    out = HER.with_suffix('.rows')
    try:
        now = compiled(HER.parent, HER)
        if write:
            out.write_text(now)
        why = [] if out.read_text() == now else ['her.rows is not her.llp\'s: ontology/ports.py --write']
    except (ValueError, OSError) as e:
        why = [str(e)]
    print('%-28s %s' % ('her (port/her.llp)', '; '.join(why) or 'ok'))
    return bool(why)


if __name__ == '__main__':
    main(sys.argv[1:])
