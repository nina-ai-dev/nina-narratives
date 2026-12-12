#!/usr/bin/env python3
"""The closed loop (methodology/HOME-MODEL.md §9): Home Assistant ↔ discovery ↔ the home's instance ↔ her rules ↔ the
carrier ↔ Home Assistant, with no model in it. Three tools, as a library and as a small shell:

    discover          the home by name (floors, rooms, devices, kinds, what each can do), built and grounded
    call NAME ACT …   a command on a name: asserted to the rules; the rule that fires is carried out over MCP
    report            each name's state as Home Assistant has it and as the rules believe it

    python3 sitl/homeloop/home_loop.py --fake sitl/homeloop/homes/house.yaml            # the fake in the process
    python3 sitl/homeloop/home_loop.py --ha http://127.0.0.1:8124 --token FILE          # a running Home Assistant
    … --script FILE       lines of the shell from a file, their output printed (a transcript)

EXPERIMENT: nothing here is in a composition or deployed.
"""
import argparse
import cmd
import io
import json
import re
import shlex
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yaml  # noqa: E402

import discover as D  # noqa: E402
import instance as I  # noqa: E402
import kinds as K  # noqa: E402

HERE = Path(__file__).resolve().parent
COMMANDS = yaml.safe_load((HERE / 'domain.yaml').read_text())['commands']
# act → (the command's atom, the capability it needs)
ACTS = {'on': 'cmd_on', 'off': 'cmd_off', 'open': 'cmd_open', 'shut': 'cmd_shut', 'stop': 'cmd_stop',
        'play': 'cmd_play', 'pause': 'cmd_pause'}
OUTCOMES = ('done', 'refused', 'auto_off', 'unreached')
# the command that changes a belief → the reading Home Assistant should give back
MOVES = {'turn_on': 'is_on', 'turn_off': 'is_off', 'vacant_off': 'is_off', 'open': 'open', 'shut': 'shut',
         'play': 'playing', 'play_idle': 'playing', 'pause': 'paused'}
FIRED = re.compile(r'^(\w+)(?:\[(.*)\])?$')


def sentences():
    """rule → its %% sentence (what she says), from the lifted source."""
    out, said = {}, None
    for line in I.LIFTED.read_text().splitlines():
        line = line.strip()
        if line.startswith('%%'):
            said = line[2:].strip()
        elif said and (m := re.match(r'^(\w+) \[dyn\] :', line)):
            out[m.group(1)], said = said, None
    return out


class Loop:
    def __init__(self, ha, out=None, seed=1):
        self.ha, self.seed = ha, seed
        self.out = Path(out or tempfile.mkdtemp(prefix='homeloop-'))
        self.home, self.built, self.repl, self.says = None, None, None, sentences()

    # ── discover ──
    def discover(self):
        """The home by name, its instance built and grounded, her rules loaded on it: {home, changes, naming (what
        is wrong with the names: empty is right), built: {hash, events, seconds}}."""
        from metis.lang.repl import Repl
        home = D.discover(self.ha.registries())
        changes = D.changes(self.home, home)
        naming = D.naming_checks(home)
        self.built = I.build(home, self.out)
        self.home = home
        self.repl = Repl(self.built['program'], seed=self.seed, stdout=io.StringIO())
        self.sync()
        return {'home': home, 'changes': changes, 'naming': naming, 'built': self.built}

    # ── the readings: Home Assistant's states, as the world would publish them every beat ──
    def _hold(self, atom, present):
        have = self.repl.counts.get(atom, 0)
        if present and not have:
            self.repl.do_assert(atom)
        elif have and not present:
            self.repl.do_retract('%s %d' % (atom, have))

    def sync(self):
        states = {s['entity_id']: s for s in self.ha.states()}
        for n, d in self.home['devices'].items():
            s = states.get(d['entity'])
            now = K.readings(d['entity'].split('.', 1)[0], s['state'] if s else None, d['can'])
            for family in K.FAMILIES:
                for r in family:
                    self._hold('%s(%s)' % (r, n), r in now)
        return states

    def _run(self):
        fired = []
        for name in self.repl.run_steps(50)['fired']:
            m = FIRED.match(name)
            b = dict(x.split('=', 1) for x in m.group(2).split(',')) if m.group(2) else {}
            fired.append((m.group(1), b))
        return fired

    def _say(self, rule, b):
        """The rule's sentence, each name said as Home Assistant has it ('Living room light')."""
        def said(m):
            n = b.get(m.group(1), m.group(0))
            for g, key in (('devices', 'said'), ('settings', 'said'), ('rooms', 'name')):
                if n in self.home[g]:
                    return self.home[g][n][key]
            return n.replace('_', ' ')
        return re.sub(r'\{(\w+)\}', said, self.says.get(rule, rule))

    def _settle(self, res, fired, carry):
        """Carry out the fired commands, tell the rules what Home Assistant refused, read the states back."""
        for rule, b in fired:
            res['fired'].append(rule)
            res['said'].append(self._say(rule, b))
            if rule in COMMANDS:
                for action, entity, data in carry(rule, b):
                    ok, reply = self.ha.call(action, entity, data)
                    res['called'].append({'action': action, 'entity': entity, 'data': data, 'reply': reply})
                    if not ok and 'D' in b:
                        self.repl.do_assert('failed(%s)' % b['D'])
                        for r2, b2 in self._run():
                            res['fired'].append(r2)
                            res['said'].append(self._say(r2, b2))
        # what the rules now believe against what Home Assistant says: a device that took the call and did not move
        states = {s['entity_id']: s for s in self.ha.states()}
        res['disobeyed'] = []
        for rule, b in fired:
            if rule in MOVES and res['called']:
                d = self.home['devices'][b['D']]
                s = states.get(d['entity'])
                if MOVES[rule] not in K.readings(d['entity'].split('.', 1)[0], s['state'] if s else None, d['can']):
                    res['disobeyed'].append(b['D'])
        counts = self.repl.counts
        res['outcome'] = ('failed' if any(a.startswith('unreached(') for a in counts) else
                          'done' if any(a.startswith(('done(', 'auto_off(')) for a in counts) else
                          'refused' if any(a.startswith('refused(') for a in counts) else 'unanswered')
        for a in [a for a in counts if a.split('(')[0] in OUTCOMES or a.startswith('cmd_')]:
            self.repl.do_retract('%s %d' % (a, counts[a]))      # read; an unanswered command is taken back
        self.sync()
        return res

    # ── call ──
    def call(self, name, act, what=None, value=None, unchecked=False):
        """A command on a name. `act`: on off open shut stop play pause; set (with `what`, a level's or a mode's
        name as Home Assistant has it, and `value`); tune (a setting's name, with `value`). → {outcome: done |
        refused | failed | invalid | unanswered, fired, said, called}. `unchecked` sends a value past the carrier's
        own check, to see Home Assistant refuse it."""
        res = {'name': name, 'act': act, 'fired': [], 'said': [], 'called': []}
        if act == 'tune':
            return self._tune(res, name, value, unchecked)
        dev = self.home['devices'].get(name)
        target = name if dev else 'no_device'
        if act == 'set':
            cap, service, data, err = K.set_call(dev, what, value) if dev else (None, None, None, None)
            if dev and cap is None:
                # not a level or a mode of this device: asked of the rules as the capability it would be
                try:
                    float(value)
                    cap = 'level'
                except (TypeError, ValueError):
                    cap = 'mode'
                if cap in dev['can']:
                    return {**res, 'outcome': 'invalid', 'said': ['%s has no %s to set (it has: %s)' % (
                        name, what, ', '.join([*dev['levels'], *dev['modes']]))]}
            if err and unchecked:
                x = dev['levels'].get(what) or dev['modes'][what]
                service, data, err = x['service'], {x['field']: value}, None
            if err:
                return {**res, 'outcome': 'invalid', 'said': [err]}
            atom = 'cmd_set(%s,%s)' % (target, cap or 'level')

            def carry(rule, b):
                return [(service, dev['entity'], data)] if rule == 'set' else []
        elif act in ACTS:
            atom = '%s(%s)' % (ACTS[act], target)

            def carry(rule, b):
                d = self.home['devices'][b['D']]
                return [(K.service(rule, d['entity']), d['entity'], {})]
        else:
            return {**res, 'outcome': 'invalid', 'said': ['no act %s' % act]}
        self.sync()
        self.repl.do_assert(atom)
        return self._settle(res, self._run(), carry)

    def _tune(self, res, name, value, unchecked):
        st = self.home['settings'].get(name)
        target, service, data = name if st else 'no_setting', None, None
        if st:
            states = {s['entity_id']: s for s in self.ha.states()}
            service, data, err = K.setting_call(st['domain'], states[st['entity']].get('attributes') or {}, value)
            if err and unchecked:
                service, data, err = 'number.set_value', {'value': float(value)}, None
            if err:
                return {**res, 'outcome': 'invalid', 'said': ['%s is %s' % (name, err)]}
        self.sync()
        self.repl.do_assert('cmd_tune(%s)' % target)
        return self._settle(res, self._run(), lambda rule, b: [(service, st['entity'], data)] if rule == 'tune' else [])

    def vacant(self, room, vacant=True):
        """The room has been vacant a while (the semantic world's presence reading, stood in for here): what her
        rules do without being asked."""
        res = {'name': room, 'act': 'vacant', 'fired': [], 'said': [], 'called': []}
        if room not in self.home['rooms']:
            return {**res, 'outcome': 'invalid', 'said': ['no room %s' % room]}
        self.sync()
        self._hold('nobody(%s)' % room, vacant)

        def carry(rule, b):
            d = self.home['devices'][b['D']]
            return [(K.service(rule, d['entity']), d['entity'], {})]
        return self._settle(res, self._run(), carry)

    # ── report ──
    def report(self):
        """Each device as Home Assistant has it and as the rules believe it (no reading taken first: a device that
        did not obey shows here, and the next reading corrects the belief)."""
        states = {s['entity_id']: s for s in self.ha.states()}
        rows = []
        for n, d in self.home['devices'].items():
            s = states.get(d['entity']) or {'state': None, 'attributes': {}}
            ha = K.readings(d['entity'].split('.', 1)[0], s['state'], d['can'])
            believed = [r for family in K.FAMILIES for r in family if self.repl.counts.get('%s(%s)' % (r, n))]
            rows.append({'name': n, 'room': d['room'], 'kind': d['kind'], 'entity': d['entity'], 'state': s['state'],
                         'values': K.current(d, s), 'ha': ha, 'believed': believed, 'agree': sorted(ha) == sorted(believed)})
        for n, st in self.home['settings'].items():
            s = states.get(st['entity']) or {'state': None}
            rows.append({'name': n, 'setting_of': st['device'], 'entity': st['entity'], 'state': s['state']})
        return rows

    def find(self, words):
        """The names a person's words lead to."""
        w = ' '.join(words.lower().split())
        return [n for g in ('devices', 'settings', 'rooms') for n, x in self.home[g].items() if w in x['words']]


class Shell(cmd.Cmd):
    prompt = 'home> '

    def __init__(self, loop, **kw):
        super().__init__(**kw)
        self.loop = loop

    def say(self, s=''):
        self.stdout.write(s + '\n')

    def do_discover(self, arg):
        """discover — the home by name, from Home Assistant's registries; its instance built and grounded"""
        r = self.loop.discover()
        h, b = r['home'], r['built']
        self.say('floors: %s' % (' '.join(h['floors']) or '(none)'))
        for n, room in h['rooms'].items():
            self.say('room %s%s' % (n, ('  on ' + room['floor']) if room['floor'] else ''))
        for n, d in h['devices'].items():
            what = ', '.join([*d['can'], *('%s %s..%s' % (k, v['min'], v['max']) for k, v in d['levels'].items()),
                              *('%s {%s}' % (k, ' '.join(v['options']) if v['options'] else 'a value') for k, v in d['modes'].items())])
            self.say('device %s  %s in %s  [%s]  %s' % (n, d['kind'], d['room'], what, d['entity']))
        for n, s in h['settings'].items():
            self.say('setting %s  of %s  %s' % (n, s['device'], s['entity']))
        if h['unmodelled']:
            self.say('not modelled: ' + '; '.join('%s (%s)' % (u['entity'], u['why']) for u in h['unmodelled']))
        for f in h['findings']:
            self.say('finding: ' + f)
        for k in ('added', 'removed'):
            if r['changes'][k]:
                self.say('%s: %s' % (k, ' '.join(r['changes'][k])))
        for old, new in r['changes']['renamed']:
            self.say('renamed: %s -> %s' % (old, new))
        self.say('naming: %s' % ('right' if not r['naming'] else '; '.join(r['naming'])))
        self.say('built: instance %s, %d ground events, %.3f s' % (b['hash'], b['events'], b['seconds']))

    def do_call(self, arg):
        """call NAME ACT [WHAT] [VALUE] — on off open shut stop play pause | set WHAT VALUE | tune VALUE"""
        a = shlex.split(arg)
        if len(a) < 2:
            return self.say('usage: call NAME ACT [WHAT] [VALUE]')
        if a[1] == 'set' and len(a) == 4:
            r = self.loop.call(a[0], 'set', a[2], a[3])
        elif a[1] == 'tune' and len(a) == 3:
            r = self.loop.call(a[0], 'tune', value=a[2])
        else:
            r = self.loop.call(a[0], a[1])
        self.result(r)

    def result(self, r):
        self.say('%s: %s%s' % (r['outcome'], ' '.join(r['fired']) or '-', ''.join('  "%s"' % s for s in r['said'])))
        for c in r['called']:
            self.say('  mcp %s %s %s -> %s' % (c['action'], c['entity'], json.dumps(c['data'], sort_keys=True), c['reply']))
        for n in r.get('disobeyed') or []:
            self.say('  %s did not do it: Home Assistant still says otherwise (the reading corrects the belief)' % n)

    def do_vacant(self, arg):
        """vacant ROOM — the room has been vacant a while (the presence reading)"""
        self.result(self.loop.vacant(arg.strip()))
        self.loop.vacant(arg.strip(), False)

    def do_report(self, arg):
        """report — each name as Home Assistant has it, and as the rules believe it"""
        for r in self.loop.report():
            if 'setting_of' in r:
                self.say('%s = %s' % (r['name'], r['state']))
                continue
            vals = ' '.join('%s=%s' % kv for kv in r['values'].items())
            self.say('%s: %s%s  rules: %s%s' % (r['name'], r['state'], ('  ' + vals) if vals else '',
                                               ' '.join(r['believed']), '' if r['agree'] else '  DISAGREE (Home Assistant: %s)' % ' '.join(r['ha'])))

    def do_find(self, arg):
        """find WORDS — the names a person's words lead to"""
        self.say(' '.join(self.loop.find(arg)) or '(none)')

    def do_sync(self, arg):
        """sync — read Home Assistant's states into the rules (a beat)"""
        self.loop.sync()

    def do_quit(self, arg):
        """quit"""
        return True

    do_EOF = do_quit

    def emptyline(self):
        pass


def backend(args):
    if args.fake:
        from fake import FakeHA
        return FakeHA(yaml.safe_load(Path(args.fake).read_text()))
    from ha import HA
    return HA(args.ha, Path(args.token).expanduser().read_text().strip())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--fake', help='a household file (homes/*.yaml): the fake Home Assistant in the process')
    ap.add_argument('--ha', help="a running Home Assistant's URL")
    ap.add_argument('--token', help="its token's file (never printed)")
    ap.add_argument('--out', help='the build directory (default: a temporary one)')
    ap.add_argument('--script', help='lines of the shell, run and printed')
    args = ap.parse_args()
    if not args.fake and not args.ha:
        ap.error('--fake FILE or --ha URL')
    sh = Shell(Loop(backend(args), args.out))
    if args.script:
        for line in Path(args.script).read_text().splitlines():
            if line.strip() and not line.startswith('#'):
                print(sh.prompt + line)
                sh.onecmd(line)
        return
    sh.onecmd('discover')
    sh.cmdloop()


if __name__ == '__main__':
    main()
