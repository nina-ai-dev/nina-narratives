"""A home from Home Assistant's registries (methodology/HOME-MODEL.md §3-§4): floors, rooms, devices and settings by
name, each with its kind, what it can do, its words and the registry id it stands for. No pool is bound and nothing is
dropped for want of a slot: what her model has no kind for is listed, not hidden.

`registries` is Home Assistant's own lists (its websocket API: config/floor_registry/list, config/area_registry/list,
config/device_registry/list, config/entity_registry/list, get_states):

    {floors: [{floor_id, name, level, aliases}], areas: [{area_id, name, floor_id, aliases}],
     devices: [{id, name, name_by_user, area_id, model, manufacturer, disabled_by}],
     entities: [{id, entity_id, device_id, area_id, name, original_name, has_entity_name, entity_category,
                 disabled_by, hidden_by}],
     states: [{entity_id, state, attributes}]}

The home:

    {floors: {name: {id, name, words}}, rooms: {name: {id, floor, name, words, presence: entity | None}},
     devices: {name: {id, device_id, entity, room, kind, can, levels, modes, words, said}},
     settings: {name: {id, entity, device, domain, words, said}},
     unmodelled: [{entity, why}], findings: [text]}
"""
import kinds as K
import naming as N


PRESENCE = ('occupancy', 'presence', 'motion')


def _words(*texts):
    out = []
    for t in texts:
        t = ' '.join((t or '').lower().split())
        if t and t not in out:
            out.append(t)
    return out


def discover(reg):
    names = N.Names()
    home = {'floors': {}, 'rooms': {}, 'devices': {}, 'settings': {}, 'unmodelled': [], 'findings': names.findings}
    floors = reg.get('floors') or []
    storeyed = len(floors) > 1          # a home of one floor, or none, has no floor in its names
    floor_of = {}
    for f in floors:
        n = N.floor_name(names, f['name'])
        floor_of[f['floor_id']] = n
        home['floors'][n] = {'id': f['floor_id'], 'name': f['name'], 'words': _words(f['name'], *(f.get('aliases') or []))}
    room_of, area_name = {}, {}
    for a in reg.get('areas') or []:
        fl = floor_of.get(a.get('floor_id'))
        n = N.room_name(names, a['name'], fl if storeyed else None)
        room_of[a['area_id']], area_name[a['area_id']] = n, a['name']
        words = _words(a['name'], *(a.get('aliases') or []))
        if fl and storeyed:
            words += _words(home['floors'][fl]['name'] + ' ' + a['name'])
        home['rooms'][n] = {'id': a['area_id'], 'floor': fl, 'name': a['name'], 'words': words, 'presence': None}

    states = {s['entity_id']: s for s in reg.get('states') or []}
    devices = {d['id']: d for d in reg.get('devices') or [] if not d.get('disabled_by')}
    by_device, alone = {}, []
    for e in reg.get('entities') or []:
        if e.get('disabled_by') or e.get('hidden_by'):
            continue
        if e['entity_id'] not in states:
            home['unmodelled'].append({'entity': e['entity_id'], 'why': 'no state'})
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
        if domain(e) != 'binary_sensor' or attrs(e).get('device_class') not in PRESENCE or area_id not in room_of:
            return False
        room = home['rooms'][room_of[area_id]]
        room['presence'] = room['presence'] or e['entity_id']
        return True

    def add_device(e, said, area_id, device_id):
        k = kind(e)
        can, levels, modes = K.features(domain(e), attrs(e))
        room = room_of.get(area_id)
        n = N.device_name(names, said, room, area_name.get(area_id, ''), K.WORD[k])
        home['devices'][n] = {'id': e['id'], 'device_id': device_id, 'entity': e['entity_id'], 'room': room or 'nowhere',
                              'kind': k, 'can': can, 'levels': levels, 'modes': modes, 'said': said,
                              'words': _words(said, attrs(e).get('friendly_name'))}
        return n

    def add_setting(e, device, device_said, label):
        n = N.setting_name(names, label, device, device_said)
        home['settings'][n] = {'id': e['id'], 'entity': e['entity_id'], 'device': device, 'domain': domain(e),
                               'said': '%s %s' % (device_said, label), 'words': _words('%s %s' % (device_said, label))}

    for did, es in by_device.items():
        d = devices[did]
        said = d.get('name_by_user') or d.get('name') or ''
        mains = [e for e in es if kind(e)]
        first = None
        for e in mains:
            own = own_name(e, said)
            if len(mains) > 1 and own is None and first is not None:
                own = K.WORD[kind(e)]       # two main features of one device: the second by its kind
            n = add_device(e, ('%s %s' % (said, own)) if own and len(mains) > 1 else said,
                           e.get('area_id') or d.get('area_id'), did)
            first = first or n
        for e in es:
            if e in mains:
                continue
            if first and e.get('entity_category') == 'config' and domain(e) in K.SETTING_DOMAINS:
                add_setting(e, first, home['devices'][first]['said'], own_name(e, said) or domain(e))
            elif presence(e, e.get('area_id') or d.get('area_id')):
                pass
            else:
                home['unmodelled'].append({'entity': e['entity_id'], 'why': 'no kind of mine for %s%s' % (
                    domain(e), (' (%s)' % e['entity_category']) if e.get('entity_category') else '')})
    for e in alone:
        if kind(e):
            add_device(e, e.get('name') or e.get('original_name') or attrs(e).get('friendly_name') or e['entity_id'],
                       e.get('area_id'), None)
        elif presence(e, e.get('area_id')):
            pass
        else:
            home['unmodelled'].append({'entity': e['entity_id'], 'why': 'no kind of mine for %s' % domain(e)})

    # a room's only device of a kind is also "the <room> <kind>"
    for r, room in home['rooms'].items():
        for k in K.KINDS:
            of = [n for n, d in home['devices'].items() if d['room'] == r and d['kind'] == k]
            if len(of) == 1:
                d = home['devices'][of[0]]
                d['words'] = _words(*d['words'], '%s %s' % (room['name'], K.WORD[k].replace('_', ' ')))
    return home


def naming_checks(home):
    """What is wrong with the home's names (empty: right): an identifier each, one thing each, no room said twice,
    the floor in a name only where the home has floors, a round trip to the registry id, words for each."""
    bad = []
    groups = ('floors', 'rooms', 'devices', 'settings')
    every = [n for g in groups for n in home[g]]
    for n in N.check(every):
        bad.append('%s is no identifier of the rules' % n)
    if len(set(every)) != len(every):
        bad.append('a name stands for two things: %s' % sorted({n for n in every if every.count(n) > 1}))
    storeyed = len(home['floors']) > 1
    for n, r in home['rooms'].items():
        if storeyed and r['floor'] and not n.startswith(r['floor'] + '_'):
            bad.append('room %s does not begin with its floor %s' % (n, r['floor']))
        if not storeyed and r['floor'] and n.startswith(r['floor'] + '_') and not N.part(r['name'], 'room').startswith(r['floor'] + '_'):
            bad.append('room %s carries a floor in a home of one floor' % n)
    for n, d in home['devices'].items():
        if d['room'] != 'nowhere':
            if not n.startswith(d['room'] + '_'):
                bad.append('device %s does not begin with its room %s' % (n, d['room']))
            area = N.part(home['rooms'][d['room']]['name'], 'room')
            rest = n[len(d['room']) + 1:]
            if rest == area or rest.startswith(area + '_'):
                bad.append('device %s says its room twice' % n)
        if not d['words']:
            bad.append('device %s has no words' % n)
    for n, s in home['settings'].items():
        if not n.startswith(s['device'] + '_'):
            bad.append('setting %s does not begin with its device %s' % (n, s['device']))
    ids = {}
    for g in ('devices', 'settings'):
        for n, x in home[g].items():
            if x['id'] in ids:
                bad.append('%s and %s stand for one registry entry' % (ids[x['id']], n))
            ids[x['id']] = n
    return bad


def changes(before, after):
    """What a new discovery changed, by registry id: {added, removed, renamed: [(old, new)]} of devices and settings."""
    out = {'added': [], 'removed': [], 'renamed': []}
    for g in ('devices', 'settings'):
        old = {x['id']: n for n, x in (before or {}).get(g, {}).items()}
        new = {x['id']: n for n, x in after[g].items()}
        out['added'] += sorted(new[i] for i in new if i not in old)
        out['removed'] += sorted(old[i] for i in old if i not in new)
        out['renamed'] += sorted((old[i], new[i]) for i in new if i in old and old[i] != new[i])
    return out
