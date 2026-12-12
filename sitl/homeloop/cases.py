#!/usr/bin/env python3
"""The closed loop's cases (methodology/HOME-MODEL.md §9), written over whatever home is discovered, so the same
cases run on the fake in the process and on a running Home Assistant: every device's every capability once, each with
its control (the same wish again, a value out of bounds, a wish the device cannot take), a device not in the home, a
vacant room, a second discovery, and, where the backend can (the fake: a device gone deaf, unavailable, renamed,
added; a running Home Assistant: renamed), what the home's owner changes.

    python3 sitl/homeloop/cases.py --fake sitl/homeloop/homes/house.yaml
    python3 sitl/homeloop/cases.py --ha http://127.0.0.1:8124 --token FILE

Exit 1 when a case is wrong. EXPERIMENT: nothing here is in a composition or deployed.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from home_loop import Loop, backend  # noqa: E402


class Cases:
    def __init__(self, loop):
        self.loop, self.rows = loop, []

    def row(self, case, ok, got=''):
        self.rows.append({'case': case, 'ok': bool(ok), 'got': got})
        return ok

    def expect(self, case, r, outcome, rule=None, calls=None, value=None):
        """One call's verdict: its outcome, the rule that answered, how many MCP calls it made."""
        ok = r['outcome'] == outcome and (rule is None or rule in r['fired']) and (calls is None or len(r['called']) == calls)
        got = '%s %s, %d call(s)' % (r['outcome'], ' '.join(r['fired']) or '-', len(r['called']))
        if r['called']:
            got += ': ' + '; '.join('%s %s -> %s' % (c['action'], json.dumps(c['data'], sort_keys=True), c['reply']) for c in r['called'])
        if r.get('disobeyed'):
            ok, got = False, got + '; did not obey: ' + ' '.join(r['disobeyed'])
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

    # ── the cases ──
    def names(self):
        r = self.loop.discover()
        h = r['home']
        self.row('names: every name right (an identifier, one thing, no room twice, the floor rule, a round trip)',
                 not r['naming'], '; '.join(r['naming']) or '%d floors, %d rooms, %d devices, %d settings' % (
                     len(h['floors']), len(h['rooms']), len(h['devices']), len(h['settings'])))
        self.row('built: the home grounds', r['built']['events'] > 0,
                 'instance %s: %d ground events in %.3f s' % (r['built']['hash'], r['built']['events'], r['built']['seconds']))
        return r

    def device(self, n):
        L, d = self.loop, self.loop.home['devices'][n]
        if 'power' in d['can']:
            if 'is_on' in self.reading(n)['ha']:
                L.call(n, 'off')
            self.expect('%s on' % n, L.call(n, 'on'), 'done', 'turn_on', 1)
            self.row('%s on: Home Assistant says on' % n, 'is_on' in self.reading(n)['ha'], self.reading(n)['state'])
            self.expect('%s on again: refused, nothing called' % n, L.call(n, 'on'), 'refused', 'on_already', 0)
        else:
            self.expect('%s on: it has no power, refused by a rule' % n, L.call(n, 'on'), 'refused', 'on_lacks', 0)
        for what, lv in d['levels'].items():
            mid = 0.5 if lv['max'] == 1 else int((float(lv['min']) + float(lv['max'])) // 2)
            r = L.call(n, 'set', what, mid)
            self.expect('%s set %s %s' % (n, what, mid), r, 'done', 'set', 1, (mid, self.reading(n)['values'][what]))
            over = float(lv['max']) + 1
            self.expect('%s set %s %s: out of its bounds, not asked' % (n, what, over), L.call(n, 'set', what, over), 'invalid', None, 0)
            r = L.call(n, 'set', what, over, unchecked=True)
            have = self.reading(n)['values'][what]
            if r['outcome'] == 'failed':        # Home Assistant refuses it: said, and nothing changed
                self.expect('%s set %s %s past the check: Home Assistant refuses, not done' % (n, what, over), r, 'failed', 'not_reached', 1, (mid, have))
            else:                               # or takes it and keeps it within the entity's bounds
                self.row('%s set %s %s past the check: Home Assistant keeps it within its bounds' % (n, what, over),
                         r['outcome'] == 'done' and float(have) <= float(lv['max']), '%s; Home Assistant has %s' % (r['outcome'], have))
                L.call(n, 'set', what, mid)
        for what, md in d['modes'].items():
            if md['options'] is None:
                r = L.call(n, 'set', what, [10, 20, 30])
                self.expect('%s set %s' % (n, what), r, 'done', 'set', 1, ([10, 20, 30], list(self.reading(n)['values'][what] or [])))
                continue
            now = str(self.reading(n)['values'][what])
            # another option than now's (never the one that switches the device off: its power has its own cases)
            off = ('off',) if what in ('hvac_mode', 'operation_mode') else ()
            pick = next((o for o in md['options'] if o != now and o not in off), None)
            if pick is None:
                continue
            r = L.call(n, 'set', what, pick)
            self.expect('%s set %s %s' % (n, what, pick), r, 'done', 'set', 1, (pick, self.reading(n)['values'][what]))
            self.expect('%s set %s to no option of it: not asked' % (n, what), L.call(n, 'set', what, 'no_such_option'), 'invalid', None, 0)
        if 'level' not in d['can']:
            self.expect('%s set a level: it has none, refused by a rule' % n, L.call(n, 'set', 'brightness', 5), 'refused', 'set_lacks', 0)
        if 'motion' in d['can']:
            if 'open' in self.reading(n)['ha']:
                L.call(n, 'shut')
            self.expect('%s open' % n, L.call(n, 'open'), 'done', 'open', 1)
            self.row('%s open: Home Assistant says open' % n, 'open' in self.reading(n)['ha'], self.reading(n)['state'])
            self.expect('%s open again: refused' % n, L.call(n, 'open'), 'refused', 'open_already', 0)
            self.expect('%s shut' % n, L.call(n, 'shut'), 'done', 'shut', 1)
            self.expect('%s shut again: refused' % n, L.call(n, 'shut'), 'refused', 'shut_already', 0)
        else:
            self.expect('%s open: not something to open, refused by a rule' % n, L.call(n, 'open'), 'refused', 'open_lacks', 0)
        if 'halt' in d['can']:
            self.expect('%s stop' % n, L.call(n, 'stop'), 'done', 'stop', 1)
        else:
            self.expect('%s stop: it cannot stop midway, refused by a rule' % n, L.call(n, 'stop'), 'refused', 'stop_lacks', 0)
        if 'playback' in d['can']:
            if 'power' in d['can'] and 'is_on' not in self.reading(n)['ha']:
                L.call(n, 'on')
            self.expect('%s play' % n, L.call(n, 'play'), 'done', None, 1)
            self.row('%s play: Home Assistant says playing' % n, 'playing' in self.reading(n)['ha'], self.reading(n)['state'])
            self.expect('%s play again: refused' % n, L.call(n, 'play'), 'refused', 'play_already', 0)
            self.expect('%s pause' % n, L.call(n, 'pause'), 'done', 'pause', 1)
            self.expect('%s pause again: refused' % n, L.call(n, 'pause'), 'refused', 'pause_paused', 0)
        else:
            self.expect('%s play: not something that plays, refused by a rule' % n, L.call(n, 'play'), 'refused', 'play_lacks', 0)
        if 'power' in d['can']:
            if 'is_on' not in self.reading(n)['ha']:
                L.call(n, 'on')
            self.expect('%s off' % n, L.call(n, 'off'), 'done', 'turn_off', 1)
            self.row('%s off: Home Assistant says off' % n, 'is_off' in self.reading(n)['ha'], self.reading(n)['state'])
            self.expect('%s off again: refused' % n, L.call(n, 'off'), 'refused', 'off_already', 0)

    def setting(self, n):
        L, st = self.loop, self.loop.home['settings'][n]
        a = next(s for s in L.ha.states() if s['entity_id'] == st['entity'])['attributes']
        if st['domain'] == 'number':
            mid = int((float(a['min']) + float(a['max'])) // 2)
            self.expect('%s tune %s' % (n, mid), L.call(n, 'tune', value=mid), 'done', 'tune', 1, (mid, int(float(self.reading(n)['state']))))
            over = float(a['max']) + 1
            self.expect('%s tune %s: out of its bounds, not asked' % (n, over), L.call(n, 'tune', value=over), 'invalid', None, 0)
            r = L.call(n, 'tune', value=over, unchecked=True)
            have = float(self.reading(n)['state'])
            self.row('%s tune %s past the check: Home Assistant refuses it, or keeps it within its bounds' % (n, over),
                     (r['outcome'] == 'failed' and have == mid) or (r['outcome'] == 'done' and have <= float(a['max'])),
                     '%s %s; Home Assistant has %s' % (r['outcome'], ' '.join(r['fired']), have))
        elif st['domain'] == 'select':
            pick = next(o for o in a['options'] if o != self.reading(n)['state'])
            self.expect('%s tune %s' % (n, pick), L.call(n, 'tune', value=pick), 'done', 'tune', 1, (pick, self.reading(n)['state']))
            self.expect('%s tune to no option of it: not asked' % n, L.call(n, 'tune', value='no_such_option'), 'invalid', None, 0)

    def absent(self):
        L = self.loop
        self.expect('a device this home does not have, on: refused by a rule, nothing called', L.call('no_such_lamp', 'on'), 'refused', 'on_absent', 0)
        self.expect('a device this home does not have, open: refused by a rule', L.call('no_such_door', 'open'), 'refused', 'open_absent', 0)
        self.expect('a device this home does not have, set: refused by a rule', L.call('no_such_lamp', 'set', 'brightness', 5), 'refused', 'set_absent', 0)
        self.expect('a setting nothing has: refused by a rule', L.call('no_such_setting', 'tune', value=1), 'refused', 'tune_unset', 0)

    def vacant(self):
        L, h = self.loop, self.loop.home
        lights = {n: d['room'] for n, d in h['devices'].items() if d['kind'] == 'light' and d['room'] != 'nowhere'}
        rooms = sorted(set(lights.values()))
        if len(rooms) < 2:
            return
        room, other = rooms[0], next(n for n, r in lights.items() if r != rooms[0])
        mine = sorted(n for n, r in lights.items() if r == room)
        for n in mine + [other]:
            if 'is_on' not in self.reading(n)['ha']:
                L.call(n, 'on')
        r = L.vacant(room)
        off = sorted(c['entity'] for c in r['called'])
        self.row('%s vacant: its lights off (%s), by the static topology' % (room, ' '.join(mine)),
                 r['outcome'] == 'done' and off == sorted(h['devices'][n]['entity'] for n in mine)
                 and all('is_off' in self.reading(n)['ha'] for n in mine),
                 '%s %s, called: %s' % (r['outcome'], ' '.join(r['fired']), ' '.join(off)))
        self.row('%s vacant: a light of another room (%s) stays on' % (room, other), 'is_on' in self.reading(other)['ha'], self.reading(other)['state'])
        L.vacant(room, False)
        L.call(other, 'off')

    def again(self, first):
        r = self.loop.discover()
        same = json.dumps(r['home'], sort_keys=True) == json.dumps(first['home'], sort_keys=True)
        self.row('a second discovery: the same names, the same instance',
                 same and r['built']['hash'] == first['built']['hash'] and not any(r['changes'].values()),
                 'instance %s; changes %s' % (r['built']['hash'], json.dumps(r['changes'])))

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
            self.expect('%s unavailable, on: refused by a rule, nothing called' % n, L.call(n, 'on'), 'refused', 'on_missing', 0)
            ha.unavailable(e, False)
        if hasattr(ha, 'deaf'):
            ha.deaf.add(e)
            r = L.call(n, 'on')
            self.row('%s takes the call and does not move: shown, and the reading corrects the belief' % n,
                     r['outcome'] == 'done' and r['disobeyed'] == [n] and self.reading(n)['agree'] and 'is_off' in self.reading(n)['believed'],
                     '%s; did not obey: %s; believed after the reading: %s' % (r['outcome'], ' '.join(r['disobeyed']), ' '.join(self.reading(n)['believed'])))
            ha.deaf.discard(e)
        if hasattr(ha, 'rename_device') and L.home['devices'][n].get('device_id'):
            said, rid = L.home['devices'][n]['said'], L.home['devices'][n]['id']
            ha.rename_device(L.home['devices'][n]['device_id'], 'Reading nook lamp')
            r = L.discover()
            new = next((x for x, d in L.home['devices'].items() if d['id'] == rid), None)
            self.row('%s renamed in Home Assistant: a new name, the same registry entry' % n,
                     (n, new) in [tuple(x) for x in r['changes']['renamed']] and not r['naming'] and new.endswith('reading_nook_lamp'),
                     'renamed %s; naming %s' % (r['changes']['renamed'], r['naming'] or 'right'))
            self.expect('the new name, on' , L.call(new, 'on'), 'done', 'turn_on', 1)
            L.call(new, 'off')
            self.expect('the old name, on: no such device now', L.call(n, 'on'), 'refused', 'on_absent', 0)
            ha.rename_device(L.home['devices'][new]['device_id'], None)
            r = L.discover()
            self.row('named back: the first name again', (new, n) in [tuple(x) for x in r['changes']['renamed']], str(r['changes']['renamed']))
        if hasattr(ha, 'add_device') and L.home['rooms']:
            before = set(L.home['devices'])
            room = next(iter(L.home['rooms'].values()))
            ha.add_device({'name': 'Reading lamp', 'area': room['name'], 'entities': [{'domain': 'light'}]})
            r = L.discover()
            self.row('a device added in Home Assistant: one new name, the others untouched',
                     len(r['changes']['added']) == 1 and not r['changes']['removed'] and not r['changes']['renamed']
                     and before <= set(L.home['devices']) and not r['naming'],
                     'added %s; instance %s, %d ground events' % (r['changes']['added'], r['built']['hash'], r['built']['events']))
            self.expect('the new device, on', L.call(r['changes']['added'][0], 'on'), 'done', 'turn_on', 1)

    def run(self):
        first = self.names()
        for n in list(self.loop.home['devices']):
            self.device(n)
        for n in list(self.loop.home['settings']):
            self.setting(n)
        self.absent()
        self.vacant()
        self.again(first)
        self.owner()
        unanswered = [r for r in self.rows if 'unanswered' in r['got']]
        self.row('no wish left unanswered by the rules', not unanswered, '%d' % len(unanswered))
        return self.rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--fake')
    ap.add_argument('--ha')
    ap.add_argument('--token')
    ap.add_argument('--out')
    ap.add_argument('--all', action='store_true', help='print every case, not only the wrong ones')
    args = ap.parse_args()
    if not args.fake and not args.ha:
        ap.error('--fake FILE or --ha URL')
    rows = Cases(Loop(backend(args), args.out)).run()
    wrong = [r for r in rows if not r['ok']]
    for r in rows if args.all else wrong:
        print('%s  %s\n      %s' % ('ok   ' if r['ok'] else 'WRONG', r['case'], r['got']))
    print('%d cases, %d wrong' % (len(rows), len(wrong)))
    sys.exit(1 if wrong else 0)


if __name__ == '__main__':
    main()
