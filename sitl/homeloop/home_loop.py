#!/usr/bin/env python3
"""The closed loop (methodology/HOME-MODEL.md §9): Home Assistant ↔ its provider's discovery ↔ the semantic world ↔
her rules ↔ the carrier ↔ Home Assistant, with no model in it and nothing compiled for the home. Her rules are one
fixed program (home_devices.llp: no device, no room in it); the home is the world's, as it was discovered; each wish
is about a subject the loop names to the world, and the rules read the world's frame of it.

    discover              the provider tells the world the home it found; the world names it
    call NAME ACT …       a wish about one device or setting: the subject, the rules, the deed, the orders over MCP
    sweep SCOPE NAME ACT  the same wish about a room, a floor or the home (optionally only one kind)
    vacant ROOM / enter ROOM   the room's presence sensor; what the world sees happen and what her rules do about it
    air ROOM TEMP [HUMIDITY]   the room's thermometer (and hygrometer) move there, a little every five minutes
    hand NAME ACT         someone changes a device themselves (on off open shut play pause), not through her
    away NAME / answers NAME   a device stops answering, and answers again (the fake only)
    report                each name's state as Home Assistant has it and as the world believes it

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
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yaml  # noqa: E402

import discover as D  # noqa: E402
import kinds as K  # noqa: E402
from world import World  # noqa: E402

HERE = Path(__file__).resolve().parent
PROGRAM = HERE / 'home_devices.llp'
MANIFEST = yaml.safe_load((HERE / 'domain.yaml').read_text())
COMMANDS = MANIFEST['commands']
# the rule that fires → the deed it is on the subject (go: the wish's own act, on all of it). A mark is an act: her
# own deed on the thing (the lights she turned off herself)
DEEDS = {'go': {}, 'vacant_off': {'act': 'turn_off', 'kind': 'light', 'mark': 'turn_off'},
         'welcome': {'act': 'turn_on', 'only': 'turn_off', 'unmark': 'turn_off'},
         'taken_back': {'only': 'turn_off', 'unmark': 'turn_off'}}       # no act: only her mark comes off
MEMBER = 'home'
# the shell's words → the act
ACTS = {'on': 'turn_on', 'off': 'turn_off', 'open': 'open', 'shut': 'shut', 'stop': 'stop', 'play': 'play',
        'pause': 'pause', 'set': 'set', 'tune': 'set'}
ARRIVALS = ('cmd', 'occurred', 'failed')
OUTCOMES = ('done', 'refused', 'auto', 'unreached', 'noticed', 'freed')
# what the world sees happen that her rules take (the package's home_event type); the world says more
TAKEN = re.search(r'^type home_event \{([^}]*)\}', PROGRAM.read_text(), re.M).group(1).split()
FIRED = re.compile(r'^(\w+)(?:\[(.*)\])?$')
GRACE = 15          # s the world gives a commanded device to obey (metis-worlds home.DefaultParams.Grace)
VACANT = 600        # s of "nobody" for a room's presence to fall (home.DefaultParams.Vacate)
BEAT = 300          # s between a room's readings as the loop moves its air
STEP = {'temperature': 0.5, 'humidity': 2.0}    # how far a reading moves a beat (the world weighs a far one as noise)


def metisc():
    import os
    for p in (os.environ.get('METISC'), HERE.parents[2] / 'perotheia-packages/metis-lang/src/metisc',
              Path.home() / 'repo/perotheia-packages/metis-lang/src/metisc'):
        if p and Path(p).is_file():
            return str(p)
    raise SystemExit('metisc is not found: set METISC')


def image():
    """The one program, grounded: {events, seconds}. The same for every home."""
    t0 = time.time()
    p = subprocess.run([metisc(), '--wire', str(PROGRAM)], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError('her rules do not ground:\n' + p.stderr[-2000:])
    return {'events': sum(1 for line in p.stdout.splitlines() if line.startswith('E')), 'seconds': round(time.time() - t0, 3)}


def sentences():
    """rule → its %% sentence (what she says)."""
    out, said = {}, None
    for line in PROGRAM.read_text().splitlines():
        line = line.strip()
        if line.startswith('%%'):
            said = line[2:].strip()
        elif said and (m := re.match(r'^(\w+) \[dyn\] :', line)):
            out[m.group(1)], said = said, None
    return out


def text(value):
    """A value as the world takes it (a word, a number in its own form)."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (list, dict)):
        return json.dumps(value)
    return str(value)


class Loop:
    def __init__(self, ha, out=None, seed=1):
        from metis.lang.repl import Repl
        self.ha, self.t = ha, 0.0
        self.world = World({MEMBER: HERE / 'domain.yaml'})
        self.repl = Repl(str(PROGRAM), seed=seed, stdout=io.StringIO())     # her rules: once, for every home
        self.says = sentences()
        self.home, self.things, self.names, self.state = None, {}, [], {}
        self.fed, self.occurred, self.surprises, self.receipts, self.sent = {}, [], [], {}, {}
        self.passed = []            # what the world said happened that no rule of hers takes (turned_off, opened, …)
        self.watched = []           # the entities the world reads: the discovered things', the rooms' presence

    # ── the world ──
    def _apply(self, ev):
        r = self.world.apply({'at': self.t, **ev})
        out = r['out']
        for line in (out.get('Lines') or {}).get(MEMBER) or []:     # the frame: her level atoms, kept current
            atom = line[1:].rsplit(' ', 1)[0].replace(' ', '')
            have = self.repl.counts.get(atom, 0)
            if line[0] == '+' and not have:
                self.repl.do_assert(atom)
            elif line[0] == '-' and have:
                self.repl.do_retract('%s %d' % (atom, have))
        self.occurred += out.get('Occurred') or []
        self.surprises += out.get('Surprises') or []
        for rc in out.get('Receipts') or []:
            self.receipts[(rc['Seq'], rc['Key'])] = rc['End']
        if r.get('state'):
            self.state = r['state']
        return r

    def sync(self, dt=1.0):
        """A beat: Home Assistant's states, as their provider hands them to the world, then the world's settle."""
        self.t += dt
        states = {s['entity_id']: s for s in self.ha.states()}
        for e in self.watched:
            s = states.get(e) or {'entity_id': e, 'state': 'unavailable', 'attributes': {}}
            told = K.told(s)
            key = json.dumps(told, sort_keys=True)
            if self.fed.get(e) != key or (e, 'pending') in self.sent:
                self.fed[e] = key
                self.sent.pop((e, 'pending'), None)
                self._apply({'kind': 'ha_state', 'ha': {**told, 'updated': self.t}})
        self._apply({'kind': 'settle'})
        return states

    # ── discover ──
    def discover(self):
        """The provider's home, told to the world; the world's names. {home (by handle), found (what changed),
        unmodelled, image}."""
        p = D.discover(self.ha.registries())
        self.t += 1
        found = self._apply({'kind': 'discovered', 'home': p['home']})['out']['Found']
        found['names'] = found.get('names') or []
        self.things, self.names = p['things'], found['names']
        by_uid = {(n['class'] if n['class'] in ('floor', 'room', 'setting') else 'device', n['uid']): n for n in found['names']}
        home = {'floors': {}, 'rooms': {}, 'devices': {}, 'settings': {}}
        for f in p['home']['floors']:
            home['floors'][by_uid['floor', f['uid']]['handle']] = f
        for r in p['home']['rooms']:
            home['rooms'][by_uid['room', r['uid']]['handle']] = r
        self.watched = [r[k] for r in p['home']['rooms'] for k in D.ROOM_READS if r.get(k)]
        for d in p['home']['devices']:
            n = by_uid['device', d['uid']]
            home['devices'][n['handle']] = {**d, **self.things[d['entity']], 'room': n.get('in')}
            self.watched.append(d['entity'])
            for s in d['settings']:
                sn = by_uid['setting', s['uid']]
                home['settings'][sn['handle']] = {**s, **self.things[s['entity']], 'device': n['handle']}
                self.watched.append(s['entity'])
        self.home = home
        self.sync()
        return {'home': home, 'found': found, 'unmodelled': p['unmodelled'], 'provider': p['home']}

    # ── the rules ──
    def _run(self):
        fired = []
        for name in self.repl.run_steps(50)['fired']:
            m = FIRED.match(name)
            b = dict(x.split('=', 1) for x in m.group(2).split(',')) if m.group(2) else {}
            fired.append((m.group(1), b))
        return fired

    def _carry(self, order, value):
        """One order of the world's, as its provider carries it: (action, entity, data), or (None, entity, why)."""
        e, t = order['entity'], self.things[order['entity']]
        if order['act'] != 'set':
            return K.service(order['act'], e), e, {}
        if value is None or text(value) != order['value'] and isinstance(value, (int, float)) and not isinstance(value, bool):
            value = order['value']      # the world's: a level of few values is ordered at its nearest
        if t['kind'] == 'setting':
            a = next((s for s in self.ha.states() if s['entity_id'] == e), {}).get('attributes') or {}
            service, data, err = K.setting_call(t['domain'], a, value)
        else:
            _, service, data, err = K.set_call(t, order['what'], value)
        return (service, e, data) if not err else (None, e, err)

    def matter(self, sel, arrival, what=None, value=None):
        """One matter brought to the rules: its subject named to the world, the arrival asserted, the deeds of the
        rules that fire carried out, the states read back. → {subject, outcome: done | refused | failed |
        quiet | unanswered, why, fired, said, called, left, disobeyed}."""
        self.sync()
        subject = self._apply({'kind': 'focus', 'member': MEMBER, 'sel': sel, 'var': what or '', 'value': text(value)})['out']['Subject']
        res = {'subject': subject, 'fired': [], 'said': [], 'called': [], 'left': [], 'disobeyed': []}
        self.repl.do_assert(arrival)
        fired, sent = self._run(), []
        while fired:
            rule, b = fired.pop(0)
            res['fired'].append(rule)
            res['said'].append(re.sub(r'\{(\w+)\}', lambda m: b.get(m.group(1), m.group(0)).replace('_', ' '), self.says.get(rule, rule)))
            if rule not in COMMANDS:
                continue
            deed = {'act': b.get('A', ''), **DEEDS.get(rule, {})}
            r = self._apply({'kind': 'act', 'member': MEMBER, 'do': deed, 'rule': rule})
            res['left'] += r['out'].get('Left') or []
            for o in r['out'].get('Orders') or []:
                action, entity, data = self._carry(o, value if deed['act'] == 'set' else None)
                ok, reply = (False, data) if action is None else self.ha.call(action, entity, data)
                res['called'].append({'action': action, 'entity': entity, 'data': data, 'reply': reply, 'handle': o['handle']})
                sent.append((r['seq'], o))
                self.sent[(entity, 'pending')] = True       # its state is read again, whether it moved or not
                if not ok:
                    self.repl.do_assert('failed(%s)' % deed['act'])
                    fired += self._run()
        # read back: an order the device took confirms; one it did not is the world's surprise after its grace
        self.sync()
        waits = [o for seq, o in sent if not self._ended(seq, o)]
        if waits:
            for o in waits:
                self.sent[(o['entity'], 'pending')] = True
            self.sync(GRACE + 1)
            res['disobeyed'] = [o['handle'] for seq, o in sent if self._ended(seq, o) == 'expired']
        counts = self.repl.counts
        res['outcome'] = ('failed' if any(a.startswith('unreached(') for a in counts) else
                          'done' if any(a.startswith(('done(', 'auto(')) for a in counts) else
                          'refused' if any(a.startswith('refused(') for a in counts) else
                          'told' if any(a.startswith('noticed(') for a in counts) else
                          'freed' if any(a.startswith('freed(') for a in counts) else
                          'quiet' if res['fired'] else 'unanswered')     # quiet: a rule took it and had nothing to do
        res['why'] = next((a[:-1].split(',')[1] for a in counts if a.startswith('refused(')), None)
        for a in [a for a in counts if a.split('(')[0] in OUTCOMES + ARRIVALS]:
            self.repl.do_retract('%s %d' % (a, counts[a]))      # read; an arrival no rule took is taken back
        self._apply({'kind': 'focus', 'member': MEMBER})        # the matter is over: no subject
        return res

    def _ended(self, seq, order):
        """How the world's prediction for an order ended (None: it still waits; an act that predicts nothing: '')."""
        ends = [end for (s, key), end in self.receipts.items() if s == seq and key.startswith(order['id'] + '.')]
        if ends:
            return ends[0]
        return '' if order['act'] == 'stop' and self.things[order['entity']]['domain'] == 'cover' else None

    # ── call ──
    def call(self, name, act, what=None, value=None):
        """A wish about one device or setting, by its handle or the words it is called by. `act`: on off open shut
        stop play pause; set (with `what`, a level's or a mode's name as Home Assistant has it, and `value`); tune (a
        setting, with `value`)."""
        if act not in ACTS:
            return {'name': name, 'act': act, 'outcome': 'invalid', 'fired': [], 'said': ['no act %s' % act], 'called': []}
        self.notice()           # what happened before the wish is brought first
        return {'name': name, 'act': act, **self.matter({'device': name}, 'cmd(%s)' % ACTS[act], what, value)}

    def sweep(self, scope, name, act, kind=None, what=None, value=None, exc=()):
        """The same wish about a room, a floor or the home, optionally only its devices of one kind."""
        self.notice()
        sel = {'home': True} if scope == 'home' else {scope: name}
        if kind:
            sel['kind'] = kind
        if exc:
            sel['except'] = list(exc)
        return {'name': name, 'act': act, **self.matter(sel, 'cmd(%s)' % ACTS[act], what, value)}

    # ── what the world sees happen ──
    def notice(self):
        """Each occurrence the world has said, brought to the rules as a person's words are: its subject named, the
        arrival asserted. One no rule of hers takes is kept in `passed`."""
        out = []
        while self.occurred:
            o = self.occurred.pop(0)
            if o['what'] not in TAKEN:
                self.passed.append(o)
                continue
            s = o['subject']
            out.append({'name': s.get('room') or s.get('device'), 'act': o['what'], **self.matter(s, 'occurred(%s)' % o['what'])})
        return out

    def _until(self, beats, dt):
        """Time passes, a beat at a time, until the world says something happened (or BEATS have passed)."""
        self.sync()
        for _ in range(beats):
            if self.occurred:
                break
            self.sync(dt)
        return self.notice()

    def presence(self, room, someone):
        """The room's presence sensor says so (the fake's state, or a running Home Assistant's state API); then time
        passes until the world has seen what it means. Each occurrence is brought to the rules with its subject."""
        e = (self.home['rooms'].get(room) or {}).get('presence')
        if not e:
            return [{'name': room, 'act': 'presence', 'outcome': 'invalid', 'fired': [], 'said': ['%s has no presence sensor' % room], 'called': []}]
        self.notice()
        self.ha.set_state(e, 'on' if someone else 'off')
        return self._until(0 if someone else (2 * VACANT) // 60, 60)

    def air(self, room, temperature=None, humidity=None):
        """The room's thermometer and hygrometer move to these, a step a beat (as air does), each beat read; what
        the world says happened on the way is brought to the rules."""
        r = self.home['rooms'].get(room) or {}
        goal = {k: float(v) for k, v in (('temperature', temperature), ('humidity', humidity)) if v is not None}
        if not goal or any(not r.get(k) for k in goal):
            return [{'name': room, 'act': 'air', 'outcome': 'invalid', 'fired': [], 'said': ['%s has no such reading' % room], 'called': []}]
        self.notice()
        states = {s['entity_id']: s for s in self.ha.states()}
        now = {k: float(states[r[k]]['state']) for k in goal}
        out = []
        while now != goal:
            for k in goal:
                d = goal[k] - now[k]
                now[k] = goal[k] if abs(d) <= STEP[k] else now[k] + STEP[k] * (1 if d > 0 else -1)
                self.ha.set_state(r[k], '%g' % now[k])
            self.sync(BEAT)
            out += self.notice()
        return out + self._until(2, BEAT)

    def by_hand(self, name, act):
        """Someone changes a device themselves: Home Assistant is called, not through her (the world sees only the
        reading); then a beat."""
        d = self.home['devices'].get(name)
        if not d or act not in ACTS or act in ('set', 'tune'):
            return [{'name': name, 'act': act, 'outcome': 'invalid', 'fired': [], 'said': ['no such device or act'], 'called': []}]
        self.notice()
        self.ha.call(K.service(ACTS[act], d['entity']), d['entity'], {})
        return self._until(1, 1)

    def away(self, name, gone=True):
        """The device stops answering (its state unavailable), or answers again: the fake's own."""
        d = self.home['devices'].get(name)
        if not d or not hasattr(self.ha, 'unavailable'):
            return [{'name': name, 'act': 'away', 'outcome': 'invalid', 'fired': [], 'said': ['not here'], 'called': []}]
        self.notice()
        self.ha.unavailable(d['entity'], gone)
        return self._until(1, 1)

    # ── report ──
    def report(self):
        """Each device as Home Assistant has it and as the world believes it (no reading taken first: a device that
        did not obey shows here, and the next reading corrects the belief)."""
        states = {s['entity_id']: s for s in self.ha.states()}
        found = self.state.get('Found') or {}
        rows = []
        for n, d in self.home['devices'].items():
            s = states.get(d['entity']) or {'state': None, 'attributes': {}}
            ha = K.readings(d['domain'], s['state'], d['can'])
            believed = K.believed(found.get(n) or {}, d['can'])
            rows.append({'name': n, 'room': d['room'], 'kind': d['kind'], 'entity': d['entity'], 'state': s['state'],
                         'values': K.current(d, s), 'world': (found.get(n) or {}).get('Vars') or {},
                         'ha': ha, 'believed': believed, 'agree': sorted(ha) == sorted(believed)})
        for n, st in self.home['settings'].items():
            s = states.get(st['entity']) or {'state': None}
            rows.append({'name': n, 'setting_of': st['device'], 'entity': st['entity'], 'state': s['state'],
                         'world': ((found.get(n) or {}).get('Vars') or {}).get('value')})
        return rows

    def find(self, words):
        """The thing a person's words lead to, as the world resolves them: a device or a setting, else a room."""
        for key in ('device', 'room', 'floor'):
            s = self._apply({'kind': 'focus', 'member': MEMBER, 'sel': {key: words}})['out']['Subject']
            if s['scope'] != 'none':
                break
        self._apply({'kind': 'focus', 'member': MEMBER})
        return s


class Shell(cmd.Cmd):
    prompt = 'home> '

    def __init__(self, loop, **kw):
        super().__init__(**kw)
        self.loop = loop

    def say(self, s=''):
        self.stdout.write(s + '\n')

    def do_discover(self, arg):
        """discover — the home its provider found, told to the world; the world's names"""
        r = self.loop.discover()
        h, f = r['home'], r['found']
        self.say('floors: %s' % (' '.join(h['floors']) or '(none)'))
        for n in f['names']:
            if n['class'] == 'room':
                self.say('room %s%s' % (n['handle'], ('  on ' + n['in']) if n.get('in') else ''))
        for n, d in h['devices'].items():
            what = ', '.join([*d['can'], *('%s %s..%s' % (k, v['min'], v['max']) for k, v in d['levels'].items()),
                              *('%s {%s}' % (k, ' '.join(v['options']) if v['options'] else 'a value') for k, v in d['modes'].items())])
            self.say('device %s  %s in %s  [%s]  %s' % (n, d['kind'], d['room'] or 'no room', what, d['entity']))
        for n, s in h['settings'].items():
            self.say('setting %s  of %s  %s' % (n, s['device'], s['entity']))
        if r['unmodelled']:
            self.say('not modelled: ' + '; '.join('%s (%s)' % (u['entity'], u['why']) for u in r['unmodelled']))
        for x in f.get('findings') or []:
            self.say('finding: ' + x)
        for k in ('added', 'removed'):
            if f.get(k):
                self.say('%s: %s' % (k, ' '.join(f[k])))
        for old, new in f.get('renamed') or []:
            self.say('renamed: %s -> %s' % (old, new))
        self.say('her rules: the same program for every home (nothing is built for this one)')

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

    def do_sweep(self, arg):
        """sweep room|floor|home [NAME] ACT [KIND] — the wish about every device there (of the kind)"""
        a = shlex.split(arg)
        if len(a) < 2 or a[0] not in ('room', 'floor', 'home'):
            return self.say('usage: sweep room|floor|home [NAME] ACT [KIND]')
        name = None if a[0] == 'home' else a[1]
        rest = a[1:] if a[0] == 'home' else a[2:]
        if not rest or rest[0] not in ACTS:
            return self.say('usage: sweep room|floor|home [NAME] ACT [KIND]')
        self.result(self.loop.sweep(a[0], name, rest[0], rest[1] if len(rest) > 1 else None))

    def result(self, r):
        s = r.get('subject') or {}
        self.say('%s%s: %s%s' % (r['outcome'], (' (%s)' % r['why']) if r.get('why') else '', ' '.join(r['fired']) or '-',
                                 ''.join('  "%s"' % x for x in r['said'])))
        if s:
            self.say('  subject: %s %s%s' % (s['scope'], s.get('name') or '', ('  [%s]' % ' '.join(s.get('members') or [])) if s['scope'] not in ('device', 'setting', 'none') else ''))
        for c in r['called']:
            self.say('  mcp %s %s %s -> %s' % (c['action'], c['entity'], json.dumps(c['data'], sort_keys=True), c['reply']))
        for x in r.get('left') or []:
            self.say('  left %s: %s' % (x['handle'], x['why']))
        for n in r.get('disobeyed') or []:
            self.say('  %s did not do it: the world waited its grace, was surprised, and believes the reading' % n)

    def do_vacant(self, arg):
        """vacant ROOM — its presence sensor says nobody, and time passes"""
        self.results(self.loop.presence(arg.strip(), False))

    def do_enter(self, arg):
        """enter ROOM — its presence sensor says someone"""
        self.results(self.loop.presence(arg.strip(), True))

    def do_air(self, arg):
        """air ROOM TEMP [HUMIDITY] — the room's air moves there, a step every five minutes"""
        a = shlex.split(arg)
        if len(a) not in (2, 3):
            return self.say('usage: air ROOM TEMP [HUMIDITY]')
        self.results(self.loop.air(a[0], None if a[1] == '-' else a[1], a[2] if len(a) > 2 else None))

    def do_hand(self, arg):
        """hand NAME ACT — someone changes the device themselves"""
        a = shlex.split(arg)
        if len(a) != 2:
            return self.say('usage: hand NAME ACT')
        self.results(self.loop.by_hand(a[0], a[1]))

    def do_away(self, arg):
        """away NAME — the device stops answering"""
        self.results(self.loop.away(arg.strip()))

    def do_answers(self, arg):
        """answers NAME — the device answers again"""
        self.results(self.loop.away(arg.strip(), False))

    def results(self, rs):
        for r in rs or [{'outcome': 'nothing occurred', 'fired': [], 'said': [], 'called': []}]:
            if r.get('act') and r['outcome'] != 'invalid':
                self.say('occurred: %s %s' % (r['act'], r.get('name') or ''))
            self.result(r)

    def do_report(self, arg):
        """report — each name as Home Assistant has it, and as the world believes it"""
        for r in self.loop.report():
            if 'setting_of' in r:
                self.say('%s = %s  world: %s' % (r['name'], r['state'], r['world']))
                continue
            vals = ' '.join('%s=%s' % kv for kv in r['values'].items())
            self.say('%s: %s%s  world: %s%s' % (r['name'], r['state'], ('  ' + vals) if vals else '',
                                               ' '.join(r['believed']), '' if r['agree'] else '  DISAGREE (Home Assistant: %s)' % ' '.join(r['ha'])))

    def do_find(self, arg):
        """find WORDS — the thing a person's words lead to"""
        s = self.loop.find(' '.join(shlex.split(arg)))
        self.say('%s %s' % (s['scope'], s.get('name') or '') if s['scope'] != 'none' else '(none)')

    def do_sync(self, arg):
        """sync — read Home Assistant's states into the world (a beat)"""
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
    ap.add_argument('--script', help='lines of the shell, run and printed')
    args = ap.parse_args()
    if not args.fake and not args.ha:
        ap.error('--fake FILE or --ha URL')
    sh = Shell(Loop(backend(args)))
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
