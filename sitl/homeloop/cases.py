#!/usr/bin/env python3
"""The closed loop's cases (methodology/HOME-MODEL.md §9), written over whatever home is discovered, so the same
cases run on the fake in the process and on a running Home Assistant: every device's every capability once, each with
its control (the same wish again, a value out of bounds, a wish the device cannot take), a thing not in the home, a
wish about a room, a floor and the whole home, a room left vacant and entered again, a second discovery, and, where
the backend can (the fake: a device gone deaf, unavailable, refusing, renamed, added; a running Home Assistant:
renamed), what the home's owner changes.

Her rules are one program for all of it: nothing is built for the home.

    python3 sitl/homeloop/cases.py --fake sitl/homeloop/homes/house.yaml
    python3 sitl/homeloop/cases.py --ha http://127.0.0.1:8124 --token FILE

Exit 1 when a case is wrong. EXPERIMENT: nothing here is in a composition or deployed.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from home_loop import Loop, backend, image, text  # noqa: E402


def equal(a, b):
    """Two values are one number."""
    try:
        return a is not None and b is not None and abs(float(a) - float(b)) < 1e-6
    except (TypeError, ValueError):
        return False


def naming(found):
    """What is wrong with the world's names (empty: right): one thing each, a device under its room, a setting
    under its device, no room said twice in a device's name."""
    bad, names = [], found['names']
    handles = [n['handle'] for n in names]
    if len(set(handles)) != len(handles):
        bad.append('a name stands for two things: %s' % sorted({h for h in handles if handles.count(h) > 1}))
    if len({(n['source'], n['class'] in ('floor', 'room', 'setting') and n['class'] or 'device', n['uid']) for n in names}) != len(names):
        bad.append('a thing has two names')
    for n in names:
        if n['class'] not in ('floor', 'room') and n.get('in') and not n['handle'].startswith(n['in'] + '_'):
            bad.append('%s does not begin with %s, where it is' % (n['handle'], n['in']))
        if not n['handle'] or not all(c.islower() or c.isdigit() or c == '_' for c in n['handle']):
            bad.append('%r is no name' % n['handle'])
    return bad


class Cases:
    def __init__(self, loop):
        self.loop, self.rows = loop, []

    def row(self, case, ok, got=''):
        self.rows.append({'case': case, 'ok': bool(ok), 'got': got})
        return ok

    def expect(self, case, r, outcome, rule=None, calls=None, value=None, disobeyed=()):
        """One matter's verdict: its outcome, the rule that answered, how many MCP calls it made."""
        ok = r['outcome'] == outcome and (rule is None or rule in r['fired']) and (calls is None or len(r['called']) == calls)
        got = '%s%s %s, %d call(s)' % (r['outcome'], (' (%s)' % r['why']) if r.get('why') else '', ' '.join(r['fired']) or '-', len(r['called']))
        if r['called']:
            got += ': ' + '; '.join('%s %s -> %s' % (c['action'], json.dumps(c['data'], sort_keys=True), c['reply']) for c in r['called'])
        if sorted(r.get('disobeyed') or []) != sorted(disobeyed):
            ok, got = False, got + '; did not obey: ' + (' '.join(r.get('disobeyed') or []) or '-')
        if value is not None:
            want, have = value
            try:
                same = float(want) == float(have)
            except (TypeError, ValueError):
                same = str(want) == str(have)
            if not same:
                ok, got = False, got + '; Home Assistant has %s, wanted %s' % (have, want)
        return self.row(case, ok, got)

    def reading(self, name):
        return next(r for r in self.loop.report() if r['name'] == name)

    def agree(self, case):
        wrong = [r['name'] for r in self.loop.report() if 'agree' in r and not r['agree']]
        return self.row(case, not wrong, 'the world and Home Assistant differ on: %s' % ' '.join(wrong) if wrong else 'every device')

    # ── the cases ──
    def names(self):
        r = self.loop.discover()
        h, bad = r['home'], naming(r['found'])
        self.row('names: the world names every thing once, a device under its room, a setting under its device',
                 not bad, '; '.join(bad) or '%d floors, %d rooms, %d devices, %d settings' % (
                     len(h['floors']), len(h['rooms']), len(h['devices']), len(h['settings'])))
        img = image()
        self.row('her rules: one program for every home, nothing built for this one', img['events'] > 0,
                 '%d ground events, whatever the home' % img['events'])
        self.agree('after the discovery the world believes what Home Assistant says')
        return r

    def device(self, n):
        L, d = self.loop, self.loop.home['devices'][n]
        if 'power' in d['can']:
            if 'is_on' in self.reading(n)['ha']:
                L.call(n, 'off')
            self.expect('%s on' % n, L.call(n, 'on'), 'done', 'go', 1)
            self.row('%s on: Home Assistant says on' % n, 'is_on' in self.reading(n)['ha'], self.reading(n)['state'])
            self.expect('%s on again: refused, nothing called' % n, L.call(n, 'on'), 'refused', 'already', 0)
        else:
            self.expect('%s on: it has no power, refused by a rule' % n, L.call(n, 'on'), 'refused', 'cannot', 0)
        for what, lv in d['levels'].items():
            now = self.reading(n)['values'][what]
            takes = [float(x) for x in lv.get('takes') or []]
            if takes:       # a level of few values, asked between two of them: ordered at the nearer, read back there
                i = next(i for i, x in enumerate(takes) if i and not equal(x, now))
                mid, ask = takes[i], round(takes[i] - 0.4 * (takes[i] - takes[i - 1]), 3)
                r = L.call(n, 'set', what, ask)
                self.expect('%s set %s %s: it takes few values, ordered at the nearest (%s)' % (n, what, text(ask), text(mid)),
                            r, 'done', 'go', 1, (mid, self.reading(n)['values'][what]))
                self.row('%s set %s: the order was the nearest value' % (n, what),
                         len(r['called']) == 1 and any(equal(v, mid) for v in r['called'][0]['data'].values()), json.dumps(r['called'][0]['data']) if r['called'] else '-')
                mid = ask
            else:
                mid = 0.5 if lv['max'] == 1 else int((float(lv['min']) + float(lv['max'])) // 2)
                if equal(now, mid):
                    mid = mid + 1 if lv['max'] != 1 else 0.25
                r = L.call(n, 'set', what, mid)
                self.expect('%s set %s %s' % (n, what, mid), r, 'done', 'go', 1, (mid, self.reading(n)['values'][what]))
            self.expect('%s set %s %s again: it is already so' % (n, what, text(mid)), L.call(n, 'set', what, mid), 'refused', 'already', 0)
            over = float(lv['max']) + 1
            self.expect('%s set %s %s: out of its own bounds, refused by a rule' % (n, what, over), L.call(n, 'set', what, over), 'refused', 'unfit', 0)
        for what, md in d['modes'].items():
            if md['options'] is None:
                rgb = [10, 20, 30] if list(self.reading(n)['values'][what] or []) != [10, 20, 30] else [30, 20, 10]
                r = L.call(n, 'set', what, rgb)
                self.expect('%s set %s' % (n, what), r, 'done', 'go', 1, (rgb, list(self.reading(n)['values'][what] or [])))
                continue
            now = str(self.reading(n)['values'][what])
            # another option than now's (never the one that switches the device off: its power has its own cases)
            off = ('off',) if what in ('hvac_mode', 'operation_mode') else ()
            pick = next((o for o in md['options'] if o != now and o not in off), None)
            if pick is None:
                continue
            r = L.call(n, 'set', what, pick)
            self.expect('%s set %s %s' % (n, what, pick), r, 'done', 'go', 1, (pick, self.reading(n)['values'][what]))
            self.expect('%s set %s to no option of it: refused by a rule' % (n, what), L.call(n, 'set', what, 'no_such_option'), 'refused', 'unfit', 0)
        self.expect('%s set what it does not have: refused by a rule' % n, L.call(n, 'set', 'no_such_level', 5), 'refused', 'cannot', 0)
        if 'motion' in d['can']:
            if 'open' in self.reading(n)['ha']:
                L.call(n, 'shut')
            self.expect('%s open' % n, L.call(n, 'open'), 'done', 'go', 1)
            self.row('%s open: Home Assistant says open' % n, 'open' in self.reading(n)['ha'], self.reading(n)['state'])
            self.expect('%s open again: refused' % n, L.call(n, 'open'), 'refused', 'already', 0)
            self.expect('%s shut' % n, L.call(n, 'shut'), 'done', 'go', 1)
            self.expect('%s shut again: refused' % n, L.call(n, 'shut'), 'refused', 'already', 0)
        else:
            self.expect('%s open: not something to open, refused by a rule' % n, L.call(n, 'open'), 'refused', 'cannot', 0)
        if 'halt' in d['can'] and 'playback' not in d['can']:
            self.expect('%s stop' % n, L.call(n, 'stop'), 'done', 'go', 1)
        elif 'halt' not in d['can']:
            self.expect('%s stop: it cannot stop midway, refused by a rule' % n, L.call(n, 'stop'), 'refused', 'cannot', 0)
        if 'playback' in d['can']:
            if 'power' in d['can'] and 'is_on' not in self.reading(n)['ha']:
                L.call(n, 'on')
            self.expect('%s play' % n, L.call(n, 'play'), 'done', 'go', 1)
            self.row('%s play: Home Assistant says playing' % n, 'playing' in self.reading(n)['ha'], self.reading(n)['state'])
            self.expect('%s play again: refused' % n, L.call(n, 'play'), 'refused', 'already', 0)
            self.expect('%s pause' % n, L.call(n, 'pause'), 'done', 'go', 1)
            self.expect('%s pause again: refused' % n, L.call(n, 'pause'), 'refused', 'already', 0)
            if 'halt' in d['can']:
                self.expect('%s stop: it was paused, and is idle' % n, L.call(n, 'stop'), 'done', 'go', 1)
                self.expect('%s stop again: it plays nothing, refused' % n, L.call(n, 'stop'), 'refused', 'already', 0)
        else:
            self.expect('%s play: not something that plays, refused by a rule' % n, L.call(n, 'play'), 'refused', 'cannot', 0)
        if 'power' in d['can']:
            if 'is_on' not in self.reading(n)['ha']:
                L.call(n, 'on')
            self.expect('%s off' % n, L.call(n, 'off'), 'done', 'go', 1)
            self.row('%s off: Home Assistant says off' % n, 'is_off' in self.reading(n)['ha'], self.reading(n)['state'])
            self.expect('%s off again: refused' % n, L.call(n, 'off'), 'refused', 'already', 0)
        said = d['said']
        if sum(1 for x in L.home['devices'].values() if x['said'].lower() == said.lower()) == 1:
            s = L.find(said)
            self.row('%s by the words it is called by ("%s")' % (n, said), s.get('name') == n, '%s %s' % (s['scope'], s.get('name')))

    def setting(self, n):
        L, st = self.loop, self.loop.home['settings'][n]
        if st['domain'] == 'number':
            mid = int((float(st['min']) + float(st['max'])) // 2)
            if float(self.reading(n)['state']) == mid:
                mid += 1
            self.expect('%s tune %s' % (n, mid), L.call(n, 'tune', value=mid), 'done', 'go', 1, (mid, int(float(self.reading(n)['state']))))
            over = float(st['max']) + 1
            self.expect('%s tune %s: out of its own bounds, refused by a rule' % (n, over), L.call(n, 'tune', value=over), 'refused', 'unfit', 0)
        elif st['domain'] == 'select':
            pick = next(o for o in st['options'] if o != self.reading(n)['state'])
            self.expect('%s tune %s' % (n, pick), L.call(n, 'tune', value=pick), 'done', 'go', 1, (pick, self.reading(n)['state']))
            self.expect('%s tune to no option of it: refused by a rule' % n, L.call(n, 'tune', value='no_such_option'), 'refused', 'unfit', 0)
        self.expect('%s on: a setting is not switched, refused by a rule' % n, L.call(n, 'on'), 'refused', 'cannot', 0)

    def absent(self):
        L = self.loop
        self.expect('a device this home does not have, on: refused by a rule, nothing called', L.call('no_such_lamp', 'on'), 'refused', 'no_such', 0)
        self.expect('a device this home does not have, open: refused by a rule', L.call('no_such_door', 'open'), 'refused', 'no_such', 0)
        self.expect('a device this home does not have, set: refused by a rule', L.call('no_such_lamp', 'set', 'brightness', 5), 'refused', 'no_such', 0)
        self.expect('a setting nothing has: refused by a rule', L.call('no_such_setting', 'tune', value=1), 'refused', 'no_such', 0)
        self.expect('a room this home does not have, off: refused by a rule', L.sweep('room', 'no_such_room', 'off'), 'refused', 'no_such', 0)

    def groups(self):
        """A wish about more than one device: the same rules, the subject a room, a floor, the home."""
        L, h = self.loop, self.loop.home
        power = {n: d for n, d in h['devices'].items() if 'power' in d['can']}
        if len(power) < 2:
            return
        ents = sorted(d['entity'] for d in power.values())
        for n in power:
            if 'is_on' in self.reading(n)['ha']:
                L.call(n, 'off')
        r = L.sweep('home', None, 'on')
        self.row('the whole home on: every device that has power, each once (%d)' % len(power),
                 r['outcome'] == 'done' and 'go' in r['fired'] and sorted(c['entity'] for c in r['called']) == ents
                 and all(x['why'] == 'cannot' for x in r['left']) and not r['disobeyed']
                 and all('is_on' in self.reading(n)['ha'] for n in power),
                 '%s %s, %d call(s), left: %s' % (r['outcome'], ' '.join(r['fired']), len(r['called']), ' '.join('%s (%s)' % (x['handle'], x['why']) for x in r['left']) or '-'))
        self.expect('the whole home on again: all of it is already so', L.sweep('home', None, 'on'), 'refused', 'already', 0)
        lights = {n: d for n, d in power.items() if d['kind'] == 'light'}
        rooms = sorted({d['room'] for d in lights.values() if d['room']})
        if rooms:
            room = rooms[0]
            mine = sorted(d['entity'] for d in lights.values() if d['room'] == room)
            r = L.sweep('room', room, 'off', kind='light')
            self.row('%s, its lights off: only those (%d), the room\'s other devices stay on' % (room, len(mine)),
                     r['outcome'] == 'done' and sorted(c['entity'] for c in r['called']) == mine
                     and all('is_on' in self.reading(n)['ha'] for n, d in power.items() if d['entity'] not in mine),
                     '%s, called: %s' % (r['outcome'], ' '.join(sorted(c['entity'] for c in r['called']))))
            self.expect('%s open: nothing there opens... or what does, does' % room, L.sweep('room', room, 'open', kind='light'), 'refused', 'cannot', 0)
        if h['floors'] and len(rooms) > 1:
            fl = next(iter(h['floors']))
            under = sorted(d['entity'] for d in power.values() if d['room'] and d['room'].startswith(fl + '_') and d['room'] != rooms[0])
            if under:
                r = L.sweep('floor', fl, 'off', exc=[rooms[0]])
                self.row('the %s floor off, except %s: its devices (%d), none of that room' % (fl, rooms[0], len(under)),
                         r['outcome'] == 'done' and sorted({c['entity'] for c in r['called']} | {h['devices'][x['handle']]['entity'] for x in r['left'] if x['why'] == 'already'}) == under,
                         '%s, called: %s' % (r['outcome'], ' '.join(sorted(c['entity'] for c in r['called']))))
        r = L.sweep('home', None, 'off')
        self.row('the whole home off: what was still on, and the rest left as already so',
                 r['outcome'] == 'done' and all('is_off' in self.reading(n)['ha'] for n in power)
                 and all(x['why'] in ('cannot', 'already') for x in r['left']),
                 '%s, %d call(s), left: %d' % (r['outcome'], len(r['called']), len(r['left'])))
        self.agree('after the sweeps the world believes what Home Assistant says')

    def vacant(self):
        """What the world sees happen: a room left vacant, and entered again. Only a room that has a presence
        sensor occurs (a running Home Assistant's fake integration has none)."""
        L, h = self.loop, self.loop.home
        lights = {n: d['room'] for n, d in h['devices'].items() if d['kind'] == 'light' and d['room'] and 'power' in d['can']}
        sensed = [r for r in sorted(set(lights.values())) if h['rooms'][r].get('presence')]
        others = [n for n, r in lights.items() if r not in sensed[:1]]
        if not sensed or not others:
            return
        room, other = sensed[0], others[0]
        mine = sorted(n for n, r in lights.items() if r == room)
        L.presence(room, True)
        for n in mine[:1] + [other]:
            if 'is_on' not in self.reading(n)['ha']:
                L.call(n, 'on')
        for n in mine[1:]:
            if 'is_on' in self.reading(n)['ha']:
                L.call(n, 'off')
        rs = L.presence(room, False)
        r = rs[0] if rs else {'outcome': 'nothing occurred', 'fired': [], 'called': [], 'subject': {}}
        off = sorted(c['handle'] for c in r['called'])
        self.row('%s left vacant: the world says so with its subject, and her rules turn off the light that was on (%s)' % (room, mine[0]),
                 len(rs) == 1 and r['act'] == 'vacated' and r['subject'].get('name') == room and r['outcome'] == 'done'
                 and 'vacant_off' in r['fired'] and off == mine[:1] and 'is_off' in self.reading(mine[0])['ha'],
                 '%s %s, called: %s' % (r['outcome'], ' '.join(r['fired']), ' '.join(off)))
        self.row('%s left vacant: a light of another room (%s) stays on' % (room, other), 'is_on' in self.reading(other)['ha'], self.reading(other)['state'])
        rs = L.presence(room, True)
        r = rs[0] if rs else {'outcome': 'nothing occurred', 'fired': [], 'called': []}
        on = sorted(c['handle'] for c in r['called'])
        self.row('%s entered again: what she had turned off is on again, and only that (the mark is the thing\'s, in the world)' % room,
                 len(rs) == 1 and r['outcome'] == 'done' and 'welcome' in r['fired'] and on == mine[:1]
                 and all('is_off' in self.reading(n)['ha'] for n in mine[1:]),
                 '%s %s, called: %s' % (r['outcome'], ' '.join(r['fired']), ' '.join(on)))
        rs = L.presence(room, False)
        L.call(mine[0], 'on')                   # the person turns it on themselves while it is marked
        rs2 = L.presence(room, True)
        r = rs2[0] if rs2 else {'outcome': 'nothing occurred', 'fired': [], 'called': []}
        self.row('%s entered, the light already on by the person\'s own hand: nothing called, the mark gone' % room,
                 len(rs) == 1 and len(rs2) == 1 and 'welcome' in r['fired'] and not r['called'], '%s %s, %d call(s)' % (r['outcome'], ' '.join(r['fired']), len(r['called'])))
        L.presence(room, False)
        rs = L.presence(room, True)
        r = rs[0] if rs else {'outcome': 'nothing occurred', 'fired': [], 'called': []}
        self.row('%s vacant and entered once more: she had turned it off again, and turns it on again' % room,
                 'welcome' in r['fired'] and sorted(c['handle'] for c in r['called']) == mine[:1], '%s %s' % (r['outcome'], ' '.join(r['fired'])))
        L.presence(room, False)                 # she turns it off and marks it; someone turns it on themselves
        rs = L.by_hand(mine[0], 'on')
        r = rs[0] if len(rs) == 1 else {'act': None, 'outcome': '%d occurred' % len(rs), 'fired': [], 'called': []}
        self.row('%s turned on by hand after she turned it off: the world says so, and she leaves it to them (her mark off, nothing called)' % mine[0],
                 r['act'] == 'turned_on' and r['outcome'] == 'freed' and 'taken_back' in r['fired'] and not r['called']
                 and r['subject'].get('name') == mine[0], '%s %s %s' % (r['act'], r['outcome'], ' '.join(r['fired'])))
        rs = L.presence(room, True)
        r = rs[0] if rs else {'outcome': 'nothing occurred', 'fired': [], 'called': []}
        self.row('%s entered after: nothing of hers to turn on again' % room,
                 len(rs) == 1 and 'entered_plain' in r['fired'] and not r['called'], '%s %s' % (r['outcome'], ' '.join(r['fired'])))
        for n in mine[:1] + [other]:
            L.call(n, 'off')

    def happened(self):
        """What the world sees happen besides a room's presence: a room's air, someone else's change, a device
        that stops answering. Her own deeds are not among them."""
        L, h = self.loop, self.loop.home
        for room, rm in h['rooms'].items():
            if not rm.get('temperature'):
                continue
            rs = L.air(room, temperature=18)
            r = rs[0] if len(rs) == 1 else {'act': '%d occurred' % len(rs), 'outcome': '', 'fired': [], 'called': [], 'said': []}
            self.row('%s cools to 18 °C: the world says it got cold, once, and she tells it' % room,
                     r['act'] == 'got_cold' and r['outcome'] == 'told' and 'still' in r['fired'] and not r['called'] and r['subject'].get('name') == room,
                     '%s %s %s' % (r['act'], r['outcome'], ' '.join(r['said'])))
            rs = L.air(room, temperature=21)
            self.row('%s warms to 21 °C again: nothing happened (it is not warm)' % room, not rs, ' '.join(r['act'] for r in rs) or '-')
            if rm.get('humidity'):
                rs = L.air(room, humidity=72)
                r = rs[0] if len(rs) == 1 else {'act': '%d occurred' % len(rs), 'outcome': '', 'fired': [], 'called': []}
                self.row('%s gets damp (72 %%): the world says it got humid, and she tells it' % room,
                         r['act'] == 'got_humid' and r['outcome'] == 'told' and 'still' in r['fired'], '%s %s' % (r['act'], r['outcome']))
                L.air(room, humidity=45)
            break
        lights = [n for n, d in h['devices'].items() if d['kind'] == 'light' and 'power' in d['can']]
        if not lights:
            return
        n = lights[-1]
        if 'is_on' in self.reading(n)['ha']:
            L.call(n, 'off')
        L.notice()
        rs = L.by_hand(n, 'on')
        r = rs[0] if len(rs) == 1 else {'act': '%d occurred' % len(rs), 'outcome': '', 'fired': [], 'called': []}
        self.row('%s turned on by hand: the world says someone did, about it; nothing of hers to take back' % n,
                 r['act'] == 'turned_on' and r['subject'].get('name') == n and 'turned_on_plain' in r['fired'] and not r['called'],
                 '%s %s %s' % (r['act'], r['outcome'], ' '.join(r['fired'])))
        before = len(L.passed)
        rs = L.by_hand(n, 'off')
        self.row('%s turned off by hand: said by the world, taken by no rule of hers' % n,
                 not rs and [o['what'] for o in L.passed[before:]] == ['turned_off'], ' '.join(o['what'] for o in L.passed[before:]) or '-')
        before = len(L.passed)
        L.call(n, 'on')
        L.call(n, 'off')
        self.row('%s on and off by her: her own deeds, no occurrence' % n,
                 not L.notice() and len(L.passed) == before, ' '.join(o['what'] for o in L.passed[before:]) or '-')
        if hasattr(L.ha, 'unavailable'):
            rs = L.away(n)
            r = rs[0] if len(rs) == 1 else {'act': '%d occurred' % len(rs), 'outcome': '', 'fired': [], 'called': []}
            self.row('%s stops answering: the world says it is lost, and she tells it' % n,
                     r['act'] == 'lost' and r['outcome'] == 'told' and 'answering' in r['fired'], '%s %s' % (r['act'], r['outcome']))
            rs = L.away(n, False)
            r = rs[0] if len(rs) == 1 else {'act': '%d occurred' % len(rs), 'outcome': '', 'fired': [], 'called': []}
            self.row('%s answers again: back, and nothing guessed of what it did meanwhile' % n,
                     r['act'] == 'back' and r['outcome'] == 'told' and len(rs) == 1, '%s %s' % (r['act'], r['outcome']))

    def again(self, first):
        r = self.loop.discover()
        f = r['found']
        self.row('a second discovery: the same names, nothing added, removed or renamed',
                 [n['handle'] for n in f['names']] == [n['handle'] for n in first['found']['names']]
                 and not f.get('added') and not f.get('removed') and not f.get('renamed'),
                 'added %s, removed %s, renamed %s' % (f.get('added') or [], f.get('removed') or [], f.get('renamed') or []))

    def owner(self):
        """What the home's owner changes, where the backend lets the test do it."""
        L, ha = self.loop, self.loop.ha
        power = [n for n, d in L.home['devices'].items() if 'power' in d['can']]
        if not power:
            return
        n = power[0]
        e = L.home['devices'][n]['entity']
        if hasattr(ha, 'unavailable'):
            ha.unavailable(e)
            self.expect('%s unavailable, on: refused by a rule, nothing called' % n, L.call(n, 'on'), 'refused', 'deaf', 0)
            ha.unavailable(e, False)
        if hasattr(ha, 'deaf'):
            ha.deaf.add(e)
            before = len(L.surprises)
            r = L.call(n, 'on')
            self.row('%s takes the call and does not move: the world waits its grace, is surprised, and believes the reading' % n,
                     r['outcome'] == 'done' and r['disobeyed'] == [n] and len(L.surprises) == before + 1
                     and self.reading(n)['agree'] and 'is_off' in self.reading(n)['believed'],
                     '%s; did not obey: %s; surprise: %s; believed after: %s' % (r['outcome'], ' '.join(r['disobeyed']),
                                                                                  '; '.join(x.get('why', '') for x in L.surprises[before:]), ' '.join(self.reading(n)['believed'])))
            ha.deaf.discard(e)
        if hasattr(ha, 'refuse'):
            ha.refuse.add(e)
            r = L.call(n, 'on')
            self.expect('%s, on: Home Assistant refuses the call: said, not done' % n, r, 'failed', 'not_reached', 1, disobeyed=[n])
            ha.refuse.discard(e)
        if hasattr(ha, 'rename_device') and L.home['devices'][n].get('device_id'):
            uid = L.home['devices'][n]['uid']
            ha.rename_device(L.home['devices'][n]['device_id'], 'Reading nook lamp')
            r = L.discover()
            new = next((x for x, d in L.home['devices'].items() if d['uid'] == uid), None)
            self.row('%s renamed in Home Assistant: a new name, the same thing' % n,
                     [n, new] in [list(x) for x in r['found'].get('renamed') or []] and not naming(r['found']) and new.endswith('reading_nook_lamp')
                     and not r['found'].get('added') and not r['found'].get('removed'),
                     'renamed %s' % (r['found'].get('renamed') or []))
            self.expect('the new name, on', L.call(new, 'on'), 'done', 'go', 1)
            L.call(new, 'off')
            self.expect('the old name, on: no such device now', L.call(n, 'on'), 'refused', 'no_such', 0)
            ha.rename_device(L.home['devices'][new]['device_id'], None)
            r = L.discover()
            self.row('named back: the first name again', [new, n] in [list(x) for x in r['found'].get('renamed') or []], str(r['found'].get('renamed') or []))
        if hasattr(ha, 'add_device') and L.home['rooms']:
            before = set(L.home['devices'])
            room = next(iter(L.home['rooms'].values()))
            ha.add_device({'name': 'Reading lamp', 'area': room['name'], 'entities': [{'domain': 'light'}]})
            r = L.discover()
            f = r['found']
            self.row('a device added in Home Assistant: one new name, the others untouched, and her rules the same program',
                     len(f.get('added') or []) == 1 and not f.get('removed') and not f.get('renamed')
                     and before <= set(L.home['devices']) and not naming(f), 'added %s' % (f.get('added') or []))
            self.expect('the new device, on', L.call(f['added'][0], 'on'), 'done', 'go', 1)

    def run(self):
        first = self.names()
        for n in list(self.loop.home['devices']):
            self.device(n)
        for n in list(self.loop.home['settings']):
            self.setting(n)
        self.absent()
        self.groups()
        self.vacant()
        self.happened()
        self.again(first)
        self.owner()
        unanswered = [r for r in self.rows if 'unanswered' in r['got']]
        self.row('no matter left unanswered by the rules', not unanswered, '%d' % len(unanswered))
        self.agree('at the end the world believes what Home Assistant says')
        return self.rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--fake')
    ap.add_argument('--ha')
    ap.add_argument('--token')
    ap.add_argument('--all', action='store_true', help='print every case, not only the wrong ones')
    args = ap.parse_args()
    if not args.fake and not args.ha:
        ap.error('--fake FILE or --ha URL')
    rows = Cases(Loop(backend(args))).run()
    wrong = [r for r in rows if not r['ok']]
    for r in rows if args.all else wrong:
        print('%s  %s\n      %s' % ('ok   ' if r['ok'] else 'WRONG', r['case'], r['got']))
    print('%d cases, %d wrong' % (len(rows), len(wrong)))
    sys.exit(1 if wrong else 0)


if __name__ == '__main__':
    main()
