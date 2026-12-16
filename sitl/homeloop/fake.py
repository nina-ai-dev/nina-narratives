"""A fake Home Assistant for the closed loop, in the process: its registries (floors, areas, devices, entities) and
state machine as Home Assistant's websocket API lists them, and its MCP server's `homeassistant__call_action` with the
services of the entity domains her model has. The same surface as ha.py (a running Home Assistant), so the loop's
cases run on either. No device exists: the entities are records.

A household is written at the registry's level (homes/*.yaml):

    floors: [Ground, Upper]
    areas: [{name: Kitchen, floor: Ground, aliases: [the galley]}]
    devices:
      - name: Kitchen light            # Home Assistant's device name, often with its area in it
        area: Kitchen
        entities:
          - {domain: light, brightness: true}                  # no name: the device's main feature
          - {domain: number, name: Intensity, category: config, min: 1, max: 5, value: 3}
    entities: [{domain: switch, name: Porch socket, area: Kitchen}]      # entities with no device
"""
import math
import copy
import re
import unicodedata
import json



def _part(text, word):
    """An id as Home Assistant slugs a name: lower-case ASCII, every run of other characters one '_'."""
    t = unicodedata.normalize('NFKD', (text or '').replace('ß', 'ss'))
    t = ''.join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r'[^a-z0-9]+', '_', t).strip('_') or word


def _entity(e):
    """An entity's state and attributes as Home Assistant's domain would publish them."""
    d = e['domain']
    a, state, f = {}, 'off', 0
    if d == 'light':
        modes = ['rgb'] if e.get('color') else ['brightness'] if e.get('brightness') else ['onoff']
        a = {'supported_color_modes': modes, 'brightness': None}
        if e.get('color'):
            a['rgb_color'] = None
    elif d == 'climate':
        f = 128 | 256
        a['hvac_modes'] = ['off'] + list(e.get('hvac_modes') or ['heat'])
        if e.get('temperature'):
            f |= 1
            a.update(min_temp=e['temperature'][0], max_temp=e['temperature'][1], temperature=e['temperature'][0])
        for key, bit, cur in (('fan_modes', 8, 'fan_mode'), ('swing_modes', 32, 'swing_mode'), ('preset_modes', 16, 'preset_mode')):
            if e.get(key):
                f |= bit
                a[key], a[cur] = list(e[key]), e[key][0]
    elif d == 'fan':
        f = 16 | 32
        if e.get('percentage'):
            f |= 1
            a['percentage'] = 0
            if e.get('speeds'):             # a fan of a few speeds: Home Assistant's own percentage_step
                a['percentage_step'] = 100 / int(e['speeds'])
        if e.get('preset_modes'):
            f |= 8
            a['preset_modes'], a['preset_mode'] = list(e['preset_modes']), None
        if e.get('oscillate'):
            f |= 2
            a['oscillating'] = False
    elif d == 'humidifier':
        a = {'min_humidity': 0, 'max_humidity': 100, 'humidity': 40, 'device_class': e.get('device_class', 'humidifier')}
        if e.get('modes'):
            f |= 1
            a['available_modes'], a['mode'] = list(e['modes']), e['modes'][0]
    elif d == 'cover':
        f, state = 1 | 2 | (8 if e.get('stop') else 0), 'closed'
        if e.get('device_class'):
            a['device_class'] = e['device_class']
        if e.get('position'):
            f |= 4
            a['current_position'] = 0
    elif d == 'water_heater':
        f = 8
        if e.get('temperature'):
            f |= 1
            a.update(min_temp=e['temperature'][0], max_temp=e['temperature'][1], temperature=e['temperature'][0])
        if e.get('operation_list'):
            f |= 2
            a['operation_list'] = list(e['operation_list']) + ['off']
    elif d == 'media_player':
        f = 128 | 256 | 1 | 16384 | (4096 if e.get('stop') else 0)
        if e.get('volume'):
            f |= 4
            a['volume_level'] = 0.2
        if e.get('sources'):
            f |= 2048
            a['source_list'], a['source'] = list(e['sources']), e['sources'][0]
    elif d == 'number':
        a, state = {'min': e.get('min', 0), 'max': e.get('max', 100), 'step': 1}, str(e.get('value', e.get('min', 0)))
    elif d == 'select':
        a, state = {'options': list(e['options'])}, e['options'][0]
    elif d == 'sensor':
        state = str(e.get('value', '21'))
        if e.get('device_class'):
            a['device_class'] = e['device_class']
    elif d == 'binary_sensor':
        a['device_class'] = e.get('device_class', 'occupancy')
    if d in ('climate', 'humidifier', 'water_heater'):     # what its own sensor measures, when it has one
        for key in ('current_temperature', 'current_humidity'):
            if e.get(key) is not None:
                a[key] = e[key]
    if f:
        a['supported_features'] = f
    return e.get('state', state), a


class FakeHA:
    def __init__(self, household):
        self.calls = []             # (action, entity_id, data, reply): the MCP server's own log
        self.deaf = set()           # entities that accept a call and do not move
        self.refuse = set()         # entities whose every call Home Assistant refuses
        self.floors, self.areas, self.devices, self.entities, self.state = [], [], [], [], {}
        self._n = 0
        h = copy.deepcopy(household or {})
        for f in h.get('floors') or []:
            self.floors.append({'floor_id': _part(f, 'floor'), 'name': f, 'level': len(self.floors), 'aliases': []})
        for a in h.get('areas') or []:
            a = {'name': a} if isinstance(a, str) else a
            self.areas.append({'area_id': self._id('area'), 'name': a['name'], 'aliases': list(a.get('aliases') or []),
                               'floor_id': _part(a['floor'], 'floor') if a.get('floor') else None})
        for d in h.get('devices') or []:
            self.add_device(d)
        for e in h.get('entities') or []:
            self._add_entity(e, None, e.get('name'), self._area(e.get('area')))

    def _id(self, what):
        self._n += 1
        return '%s%04d' % (what, self._n)

    def _area(self, name):
        for a in self.areas:
            if a['name'] == name:
                return a['area_id']
        return None

    def add_device(self, d):
        did = self._id('dev')
        self.devices.append({'id': did, 'name': d['name'], 'name_by_user': d.get('name_by_user'),
                             'area_id': self._area(d.get('area')), 'model': d.get('model'), 'manufacturer': 'Fake',
                             'disabled_by': None})
        for e in d.get('entities') or []:
            self._add_entity(e, did, d['name'], None)
        return did

    def _add_entity(self, e, did, device_name, area_id):
        # Home Assistant builds the entity id from the device's name and the entity's own (has_entity_name)
        full = ' '.join(x for x in (device_name if did else None, e.get('name')) if x) or e['domain']
        eid = base = '%s.%s' % (e['domain'], _part(full, e['domain']))
        n = 2
        while eid in self.state:
            eid, n = '%s_%d' % (base, n), n + 1
        state, attrs = _entity(e)
        attrs['friendly_name'] = full
        self.entities.append({'id': self._id('ent'), 'entity_id': eid, 'device_id': did, 'area_id': area_id,
                              'name': None, 'original_name': e.get('name') if did else full, 'has_entity_name': bool(did),
                              'entity_category': e.get('category'), 'disabled_by': None, 'hidden_by': None})
        self.state[eid] = {'entity_id': eid, 'state': state, 'attributes': attrs}

    # ── what the registries' owner does (Home Assistant's own UI) ──
    def rename_device(self, device_id, name):
        """The owner's own name for a device (None: the integration's name again)."""
        next(d for d in self.devices if d['id'] == device_id)['name_by_user'] = name

    def unavailable(self, entity_id, gone=True):
        s = self.state[entity_id]
        if gone:
            s['_was'], s['state'] = s['state'], 'unavailable'
        else:
            s['state'] = s.pop('_was', 'off')

    def set_state(self, entity_id, state):
        """A sensor's reading (a presence sensor's on | off)."""
        self.state[entity_id]['state'] = state

    # ── the surface ha.py shares ──
    def registries(self):
        return copy.deepcopy({'floors': self.floors, 'areas': self.areas, 'devices': self.devices,
                              'entities': self.entities, 'states': self.states()})

    def states(self):
        return [{k: copy.deepcopy(v) for k, v in s.items() if not k.startswith('_')} for s in self.state.values()]

    def call(self, action, entity_id, data=None):
        """The MCP tool homeassistant__call_action {action, target: {entity_id}, data} → (done, text): Home
        Assistant's own answer, {"success": true} or {"error": …} as text."""
        data = dict(data or {})
        err = 'Entity %s refused action %s' % (entity_id, action) if entity_id in self.refuse else self._act(action, entity_id, data)
        reply = json.dumps({'error': err} if err else {'success': True})
        self.calls.append((action, entity_id, data, reply))
        return err is None, reply

    def _act(self, action, eid, data):
        s = self.state.get(eid)
        if s is None:
            return 'Referenced entities %s are missing or not currently available' % eid
        dom, _, svc = action.partition('.')
        if dom != eid.split('.', 1)[0]:
            return 'Entity %s does not support action %s' % (eid, action)
        if s['state'] == 'unavailable' or eid in self.deaf:
            return None             # accepted; nothing moves
        a = s['attributes']

        def within(v, lo, hi, what):
            if not isinstance(v, (int, float)) or v < lo or v > hi:
                return 'Provided %s %s is not valid. Accepted range is %s to %s' % (what, v, lo, hi)

        def among(v, opts, what):
            if v not in opts:
                return '%s %s is not valid. Valid %ss are: %s' % (what.capitalize(), v, what, ', '.join(map(str, opts)))

        if svc == 'turn_off':
            s['state'] = 'off'
            return None
        if dom in ('light', 'switch', 'fan', 'humidifier') and svc == 'turn_on':
            if dom == 'light' and 'brightness_pct' in data:
                if 'brightness' not in a['supported_color_modes'] and 'rgb' not in a['supported_color_modes']:
                    return 'Entity %s does not support brightness' % eid
                bad = within(data['brightness_pct'], 0, 100, 'brightness')
                if bad:
                    return bad
                a['brightness'] = round(255 * data['brightness_pct'] / 100)
            if dom == 'light' and 'rgb_color' in data:
                a['rgb_color'] = list(data['rgb_color'])
            s['state'] = 'on'
            return None
        if dom == 'climate':
            if svc == 'turn_on':
                s['state'] = a['hvac_modes'][1]
            elif svc == 'set_hvac_mode':
                bad = among(data.get('hvac_mode'), a['hvac_modes'], 'HVAC mode')
                if bad:
                    return bad
                s['state'] = data['hvac_mode']
            elif svc == 'set_temperature':
                bad = within(data.get('temperature'), a['min_temp'], a['max_temp'], 'temperature')
                if bad:
                    return bad
                a['temperature'] = data['temperature']
            elif svc in ('set_fan_mode', 'set_swing_mode', 'set_preset_mode'):
                key = svc[4:]
                bad = among(data.get(key), a.get(key + 's') or [], key.replace('_', ' '))
                if bad:
                    return bad
                a[key] = data[key]
            else:
                return 'Action %s not found' % action
            return None
        if dom == 'fan':
            if svc == 'set_percentage':
                bad = within(data.get('percentage'), 0, 100, 'percentage')
                if bad:
                    return bad
                pct = data['percentage']
                if a.get('percentage_step'):    # as Home Assistant: the speed the percentage falls in, said as a whole number
                    n = round(100 / a['percentage_step'])
                    pct = (math.ceil(n * pct / 100) * 100) // n
                a['percentage'], s['state'] = pct, 'on' if pct else 'off'
            elif svc == 'set_preset_mode':
                bad = among(data.get('preset_mode'), a.get('preset_modes') or [], 'preset mode')
                if bad:
                    return bad
                a['preset_mode'], s['state'] = data['preset_mode'], 'on'
            elif svc == 'oscillate':
                a['oscillating'] = bool(data.get('oscillating'))
            else:
                return 'Action %s not found' % action
            return None
        if dom == 'humidifier':
            if svc == 'set_humidity':
                bad = within(data.get('humidity'), a['min_humidity'], a['max_humidity'], 'humidity')
                if bad:
                    return bad
                a['humidity'] = data['humidity']
            elif svc == 'set_mode':
                bad = among(data.get('mode'), a.get('available_modes') or [], 'mode')
                if bad:
                    return bad
                a['mode'] = data['mode']
            else:
                return 'Action %s not found' % action
            return None
        if dom == 'cover':
            if svc == 'open_cover':
                s['state'] = 'open'
                if 'current_position' in a:
                    a['current_position'] = 100
            elif svc == 'close_cover':
                s['state'] = 'closed'
                if 'current_position' in a:
                    a['current_position'] = 0
            elif svc == 'stop_cover' and a.get('supported_features', 0) & 8:
                pass
            elif svc == 'set_cover_position' and 'current_position' in a:
                bad = within(data.get('position'), 0, 100, 'position')
                if bad:
                    return bad
                a['current_position'], s['state'] = data['position'], 'open' if data['position'] else 'closed'
            else:
                return 'Entity %s does not support action %s' % (eid, action)
            return None
        if dom == 'water_heater':
            if svc == 'turn_on':
                s['state'] = (a.get('operation_list') or ['on'])[0]
            elif svc == 'set_temperature':
                bad = within(data.get('temperature'), a['min_temp'], a['max_temp'], 'temperature')
                if bad:
                    return bad
                a['temperature'] = data['temperature']
            elif svc == 'set_operation_mode':
                bad = among(data.get('operation_mode'), a.get('operation_list') or [], 'operation mode')
                if bad:
                    return bad
                s['state'] = data['operation_mode']
            else:
                return 'Action %s not found' % action
            return None
        if dom == 'media_player':
            if svc == 'turn_on':
                s['state'] = 'idle'
            elif svc == 'media_play':
                s['state'] = 'playing'
            elif svc == 'media_pause':
                s['state'] = 'paused'
            elif svc == 'media_stop' and a.get('supported_features', 0) & 4096:
                s['state'] = 'idle'
            elif svc == 'volume_set':
                bad = within(data.get('volume_level'), 0, 1, 'volume')
                if bad:
                    return bad
                a['volume_level'] = data['volume_level']
            elif svc == 'select_source':
                bad = among(data.get('source'), a.get('source_list') or [], 'source')
                if bad:
                    return bad
                a['source'] = data['source']
            else:
                return 'Action %s not found' % action
            return None
        if dom == 'number' and svc == 'set_value':
            bad = within(data.get('value'), a['min'], a['max'], 'value')
            if bad:
                return bad
            v = data['value']
            s['state'] = str(int(v) if v == int(v) else v)
            return None
        if dom == 'select' and svc == 'select_option':
            bad = among(data.get('option'), a['options'], 'option')
            if bad:
                return bad
            s['state'] = data['option']
            return None
        return 'Action %s not found' % action
