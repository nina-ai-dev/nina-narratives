"""What a provider tells the world of the home it found (methodology/HOME-MODEL.md §3): Home Assistant's registries
as the semantic world's `discovered` event takes them (metis-worlds home.Discovered). This is the Home Assistant
plugin's part, stood in for here: it says what each thing is and can do, in Home Assistant's own vocabulary; it gives
no name and binds no pool. The world names the home (its handles) and holds it.

`registries` is Home Assistant's own lists (its websocket API: config/floor_registry/list, config/area_registry/list,
config/device_registry/list, config/entity_registry/list, get_states):

    {floors: [{floor_id, name, level, aliases}], areas: [{area_id, name, floor_id, aliases}],
     devices: [{id, name, name_by_user, area_id, model, manufacturer, disabled_by}],
     entities: [{id, entity_id, device_id, area_id, name, original_name, has_entity_name, entity_category,
                 disabled_by, hidden_by}],
     states: [{entity_id, state, attributes}]}

→ {home: the event's home {source, floors, rooms, devices: [… settings]},
   things: {entity: what the carrier needs to carry an order for it (its domain, each level's and mode's service)},
   unmodelled: [{entity, why}]}       what her model has no kind for is listed, not hidden
"""
import kinds as K

PRESENCE = ('occupancy', 'presence', 'motion')
AIR = {'temperature': 'temperature', 'humidity': 'humidity'}     # a sensor's device class → the room's reading


ROOM_READS = ('presence', 'temperature', 'humidity')     # a room's own readings, the world's to read

# what an entity measures of the area it is in, by Home Assistant's own entity model (a room variable → the state
# attribute), as the plugin's discovery (nina-ha-plugin discover roomMeasures): a climate's current_temperature and
# current_humidity, a humidifier's current_humidity. Its target of the same quantity is a level, its setting. A water
# heater's current_temperature is its water's: none. Declared only where its state reports it; the world reads it as
# the room's where the room has no sensor of its own (metis-worlds home: DDevice.Measures).
ROOM_MEASURES = {'climate': {'temperature': 'current_temperature', 'humidity': 'current_humidity'},
                 'humidifier': {'humidity': 'current_humidity'}}


def discover(reg, source='ha'):
    home = {'source': source, 'floors': [], 'rooms': [], 'devices': []}
    things, unmodelled = {}, []
    for f in reg.get('floors') or []:
        home['floors'].append({'uid': f['floor_id'], 'name': f['name'], 'words': list(f.get('aliases') or [])})
    rooms = {}
    for a in reg.get('areas') or []:
        rooms[a['area_id']] = {'uid': a['area_id'], 'name': a['name'], 'words': list(a.get('aliases') or [])}
        if a.get('floor_id'):
            rooms[a['area_id']]['floor'] = a['floor_id']
        home['rooms'].append(rooms[a['area_id']])

    states = {s['entity_id']: s for s in reg.get('states') or []}
    devices = {d['id']: d for d in reg.get('devices') or [] if not d.get('disabled_by')}
    by_device, alone = {}, []
    for e in reg.get('entities') or []:
        if e.get('disabled_by') or e.get('hidden_by'):
            continue
        if e['entity_id'] not in states:
            unmodelled.append({'entity': e['entity_id'], 'why': 'no state'})
            continue
        if e.get('device_id') in devices:
            by_device.setdefault(e['device_id'], []).append(e)
        elif e.get('device_id'):
            continue                    # its device is disabled
        else:
            alone.append(e)

    def domain(e):
        return e['entity_id'].split('.', 1)[0]

    def attrs(e):
        return states[e['entity_id']].get('attributes') or {}

    def kind(e):
        if e.get('entity_category'):
            return None
        return K.kind_of(domain(e), attrs(e).get('device_class'))

    def own_name(e, device_words):
        """The entity's own name, without its device's (None: the device's main feature)."""
        n = e.get('name') or e.get('original_name')
        if n is None and not e.get('has_entity_name'):
            n = attrs(e).get('friendly_name')
        if n and device_words and n.lower().startswith(device_words.lower()):
            n = n[len(device_words):].strip() or None
        return n

    def presence(e, area_id):
        """A room's presence sensor (a binary sensor of the occupancy, presence or motion class in its area) is the
        room's reading, not a device: the first one found."""
        if domain(e) != 'binary_sensor' or attrs(e).get('device_class') not in PRESENCE or area_id not in rooms:
            return False
        rooms[area_id].setdefault('presence', e['entity_id'])
        return True

    def air(e, area_id):
        """A room's thermometer or hygrometer (a sensor of the temperature or humidity class in its area) is the
        room's reading too, not a device: the first one of each found."""
        if domain(e) != 'sensor' or attrs(e).get('device_class') not in AIR or area_id not in rooms:
            return False
        rooms[area_id].setdefault(AIR[attrs(e)['device_class']], e['entity_id'])
        return True

    def reading(e, area_id):
        return presence(e, area_id) or air(e, area_id)

    def add_device(e, said, area_id, device_id):
        k, dom = kind(e), domain(e)
        can, levels, modes = K.features(dom, attrs(e))
        d = {'uid': e['id'], 'name': said, 'kind': k, 'entity': e['entity_id'], 'can': can,
             'read': K.read(dom, can, attrs(e).get('device_class')),
             'levels': {n: {'min': lv['min'], 'max': lv['max'], 'from': K.FROM.get(n, n), **({'takes': lv['takes']} if lv.get('takes') else {})}
                        for n, lv in levels.items()},
             'modes': {n: {'options': md['options'] or [], 'from': K.FROM.get(n, n)} for n, md in modes.items()},
             'words': [w for w in [attrs(e).get('friendly_name')] if w], 'settings': []}
        ms = {q: at for q, at in ROOM_MEASURES.get(dom, {}).items()
              if isinstance(attrs(e).get(at), (int, float)) and not isinstance(attrs(e).get(at), bool)}
        if ms:
            d['measures'] = ms
        if area_id in rooms:
            d['room'] = area_id
        home['devices'].append(d)
        things[e['entity_id']] = {'domain': dom, 'kind': k, 'can': can, 'levels': levels, 'modes': modes, 'said': said,
                                  'uid': e['id'], 'device_id': device_id}
        return d

    def add_setting(e, device, label):
        dom, a = domain(e), attrs(e)
        s = {'uid': e['id'], 'name': label, 'entity': e['entity_id']}
        if dom == 'number':
            s['min'], s['max'] = a.get('min'), a.get('max')
            if K.grid(a.get('min'), a.get('max'), a.get('step')):
                s['takes'] = K.grid(a.get('min'), a.get('max'), a.get('step'))
        elif dom == 'select':
            s['options'] = [str(o) for o in a.get('options') or []]
        else:
            s['options'] = ['on', 'off']
        device['settings'].append(s)
        things[e['entity_id']] = {'domain': dom, 'kind': 'setting', 'said': '%s %s' % (device['name'], label), 'uid': e['id']}

    for did, es in by_device.items():
        d = devices[did]
        said = d.get('name_by_user') or d.get('name') or ''
        mains = [e for e in es if kind(e)]
        first = None
        for e in mains:
            own = own_name(e, said)
            if len(mains) > 1 and own is None and first is not None:
                own = K.WORD[kind(e)]       # two main features of one device: the second by its kind
            dev = add_device(e, ('%s %s' % (said, own)) if own and len(mains) > 1 else said,
                             e.get('area_id') or d.get('area_id'), did)
            first = first or dev
        for e in es:
            if e in mains:
                continue
            if first and e.get('entity_category') == 'config' and domain(e) in K.SETTING_DOMAINS:
                add_setting(e, first, own_name(e, said) or domain(e))
            elif reading(e, e.get('area_id') or d.get('area_id')):
                pass
            else:
                unmodelled.append({'entity': e['entity_id'], 'why': 'no kind of mine for %s%s' % (
                    domain(e), (' (%s)' % e['entity_category']) if e.get('entity_category') else '')})
    for e in alone:
        if kind(e):
            add_device(e, e.get('name') or e.get('original_name') or attrs(e).get('friendly_name') or e['entity_id'],
                       e.get('area_id'), None)
        elif reading(e, e.get('area_id')):
            pass
        else:
            unmodelled.append({'entity': e['entity_id'], 'why': 'no kind of mine for %s' % domain(e)})
    return {'home': home, 'things': things, 'unmodelled': unmodelled}


def found(ha, source='ha'):
    """A backend's home as a scenario takes it (sitl/loop.py's `discovered` event `from` a file): what its provider
    found, and its first reading of every state the world reads."""
    p = discover(ha.registries(), source)
    read = set(p['things']) | {r[k] for r in p['home']['rooms'] for k in ROOM_READS if r.get(k)}
    return {'home': p['home'], 'states': [K.told(s) for s in ha.states() if s['entity_id'] in read]}


if __name__ == '__main__':
    import json
    import sys
    from pathlib import Path

    import yaml

    from fake import FakeHA
    if len(sys.argv) != 2:
        sys.exit('usage: discover.py HOUSEHOLD.yaml   (a reference home: what its provider tells the world, as JSON)')
    print(json.dumps(found(FakeHA(yaml.safe_load(Path(sys.argv[1]).read_text()))), indent=1, sort_keys=True))
