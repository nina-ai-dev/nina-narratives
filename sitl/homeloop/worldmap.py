"""The home by name as the semantic world's map (metis-worlds semantic-world `home.Map`, the form sitl/loop.py and
nina-live give it): its rooms and lights are keyed by their names (the map's keys were never bound to a pool: only
her rules' types were), each room's presence sensor is its radar. What the world has no entry for yet (every kind
but a light) is listed under `devices` with what the carrier needs, and the world does not track it: the next step
of methodology/HOME-MODEL.md §10.
"""
THRESHOLDS = {'vacant_after_s': [600, 0], 'outside_cold_c': [8.0, 10.0], 'room_cold_c': [19.0, 20.0],
              'room_warm_c': [26.0, 25.0], 'humid_pct': [65, 60]}


def world_map(home, doc=None):
    rooms = {n: {'name': r['name'].lower(), 'words': r['words']} for n, r in home['rooms'].items()}
    lights = {n: {'room': d['room'], 'words': d['words'], 'entity': d['entity']}
              for n, d in home['devices'].items() if d['kind'] == 'light' and d['room'] in rooms}
    devices = {n: {'entity': d['entity'], 'domain': d['entity'].split('.', 1)[0], 'room': d['room'], 'kind': d['kind'],
                   'can': d['can']} for n, d in home['devices'].items()}
    m = {'rooms': rooms, 'lights': lights, 'units': {}, 'tvs': {}, 'devices': devices,
         'radar': {n: r.get('presence') for n, r in home['rooms'].items()},
         'thermometers': {n: None for n in rooms}, 'sun': 'sun.sun', 'thresholds': THRESHOLDS}
    return {'_doc': doc, **m} if doc else m
