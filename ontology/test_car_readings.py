"""The car's readings (ontology/fields/car-readings.yaml) are held to the signal set and to her own words. Each claim has
a planted fault. `python3 ontology/test_car_readings.py` prints the paths, for the token her core reads with."""
import copy
import itertools
import os
import re

import car_field
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
CONTRACTS = os.path.join(os.path.dirname(HERE), 'interfaces', 'car')
FIELD = car_field.load()
READINGS = yaml.safe_load(open(os.path.join(HERE, 'fields', 'car-readings.yaml')))
CATALOGUE = car_field.signals(FIELD)


def words():
    """→ (her classes, qualities, spheres), the cabin's own among them, read off the files that state them."""
    text = ''.join(re.sub(r'%.*', '', open(os.path.join(HERE, p)).read())
                   for p in ('classes/facts.llp', 'behavior/qualities/facts.llp', 'classes/car.llp', 'behavior/cabin/facts.llp'))
    got = {'class': set(), 'quality': set(), 'sphere': set()}
    for name, parent, members in re.findall(r'^type (\w+)(?: < (\w+))?\s*\{([^}]*)\}', text, re.M):
        if (parent or name) in got:
            got[parent or name] |= set(members.split())
    return got['class'], got['quality'], got['sphere']


def spelled(row):
    """→ a row's paths, each place spelled out."""
    at = row.get('at') or {}
    return [row['path'].format(**dict(zip(at, spot))) for spot in itertools.product(*at.values())]


def port_of(name):
    """→ the port CONTRACT/PORT of interfaces/car, None where there is none."""
    contract, _, port = name.partition('/')
    path = os.path.join(CONTRACTS, contract + '.yaml')
    return yaml.safe_load(open(path))['ports'].get(port) if os.path.exists(path) else None


def said_of():
    """→ {path: what car.yaml says each value of it is}, for every property that says it (stands, ends, condition)."""
    out = {}
    for e in FIELD['entities'].values():
        for name, path in car_field.paths(e):
            p = e['properties'][name]
            words = p.get('stands') or p.get('condition') or p.get('ends')
            if isinstance(words, dict):
                out[path] = (words, 'ends' in p)
    return out


def states(r, catalogue=CATALOGUE):
    """What is wrong with the states: each a port's word for a class of hers at a sphere of hers, by car.yaml's values."""
    classes, _, spheres = words()
    out, said, taken = [], said_of(), {}
    for row in r['states']:
        port = port_of(row['port'])
        where = ', '.join(row[k] for k in ('class', 'sphere') if k in row)
        if port is None or 'family' not in port or port['keys'] != [k for k in ('class', 'sphere') if k in row]:
            out.append(f'{where}: {row["port"]} is no port of a family by class and place')
            continue
        if row['class'] not in classes or row.get('sphere', 'here') not in spheres:
            out.append(f'{where}: no class or sphere of hers')
        if sorted(port.get('order', [])) != sorted(port['family']) and port.get('several') != 'alike':
            out.append(f'{row["port"]}: its order is not its family')
        used = set(row['is'].values()) | ({row['between']} if 'between' in row else set())
        if not used <= set(port['family']) - {port['unknown']}:
            out.append(f'{where}: {sorted(used)}: no words of {row["port"]}')
        for path in spelled(row):
            if path not in catalogue:
                out.append(f'{path}: not in the catalogue')
            elif path not in said:
                out.append(f'{path}: car.yaml does not say what its values are')
            elif said[path][0] != row['is']:
                out.append(f'{path}: {row["is"]}, and car.yaml has {said[path][0]}')
            elif said[path][1] != ('between' in row):
                out.append(f'{path}: a position says what is between its ends, and nothing else does')
            if any(path.startswith(b) for b in r['left_out']):
                out.append(f'{path}: left out on purpose')
            if taken.setdefault((row['port'], path), where) != where or spelled(row).count(path) > 1:
                out.append(f'{path}: in two places')
            taken[row['port'], path] = where
    return out


def conditions(r):
    """→ every (path, when) of the file, each place spelled out."""
    rows = r['levels'] + r['going'] + r['road'] + [c for s in r['surmise'] for c in s['all']]
    for row in rows:
        for path in spelled(row):
            yield path, row.get('when')


def problems(r, catalogue=CATALOGUE):
    classes, qualities, spheres = words()
    out = []
    for path, when in conditions(r):
        row = catalogue.get(path)
        if row is None:
            out.append(f'{path}: not in the catalogue')
            continue
        if any(path.startswith(b) for b in r['left_out']):
            out.append(f'{path}: left out on purpose')
        want = (when or {}).get('is')
        if when is None or 'over' in when:
            if row['datatype'] in ('boolean', 'string'):
                out.append(f'{path}: a number is asked of a {row["datatype"]}')
        elif isinstance(want, bool):
            if row['datatype'] != 'boolean':
                out.append(f'{path}: a yes or no is asked of a {row["datatype"]}')
        elif want not in row['allowed']:
            out.append(f'{path}: {want} is no word of it')
    for row in r['levels'] + r['unsensed']:
        if row['quality'] not in qualities or row['sphere'] not in spheres:
            out.append(f'{row["quality"]}, {row["sphere"]}: no quality or sphere of hers')
    seen = [(x['quality'], x['sphere']) for x in r['levels'] + r['unsensed']]
    out += [f'{q}, {s}: said twice' for q, s in sorted({k for k in seen if seen.count(k) > 1})]
    out += [f'{x["class"]}: no class of hers' for x in r['going'] + r['surmise'] if x['class'] not in classes]
    out += [f'{x["quality"]}: its edges do not rise' for x in r['levels'] if x['edges'][1] - x['edges'][0] <= 2 * x['band']]
    return out + states(r, catalogue)


def paths(r):
    return sorted({p for p, _ in conditions(r)} | {p for row in r['states'] for p in spelled(row)})


def planted(change):
    r = copy.deepcopy(READINGS)
    change(r)
    return problems(r)


def test_the_file_as_it_is_has_no_problem():
    assert problems(READINGS) == []


def test_each_fault_is_found():
    assert planted(lambda r: r['levels'][0].update(path='Vehicle.Cabin.HVAC.Warmth')) == ['Vehicle.Cabin.HVAC.Warmth: not in the catalogue']
    assert planted(lambda r: r['road'][1].update(when={'is': 'QUICK'})) == ['Vehicle.Body.Windshield.Front.Wiping.Mode: QUICK is no word of it']
    assert planted(lambda r: r['going'][1].update(when={'over': 0})) == ['Vehicle.Cabin.HVAC.IsAirConditioningActive: a number is asked of a boolean']
    assert planted(lambda r: r['going'][0].update({'class': 'breezing'})) == ['breezing: no class of hers']
    assert planted(lambda r: r['levels'].append(dict(r['levels'][0], quality='view'))) == ['view, here: said twice']
    assert planted(lambda r: r['levels'][0].update(band=4)) == ['temperature: its edges do not rise']
    assert planted(lambda r: r['road'].append({'path': 'Vehicle.Driver.FatigueLevel', 'when': {'over': 50}})) == ['Vehicle.Driver.FatigueLevel: left out on purpose']


def test_each_fault_of_a_state_is_found():
    door, roof = 'Vehicle.Cabin.Door.Row1.DriverSide.IsOpen', 'Vehicle.Cabin.Sunroof.Position'
    at = {'side': ['DriverSide']}
    row = next(i for i, x in enumerate(READINGS['states']) if x['path'] == roof)
    first = lambda **kw: planted(lambda r: r['states'][0].update(at=at, **kw))
    assert first() == []
    assert first(**{'is': {True: 'closed', False: 'opened'}}) == [
        f"{door}: {{True: 'closed', False: 'opened'}}, and car.yaml has {{True: 'opened', False: 'closed'}}"]
    assert first(port='car_standing/standing') == ['door, here: car_standing/standing is no port of a family by class and place']
    assert first(**{'class': 'gate'}) == ['gate, here: no class or sphere of hers']
    assert first(sphere='front') == ['door, front: no class or sphere of hers']
    assert first(path='Vehicle.Cabin.Door.Row1.{side}.IsAjar') == ['Vehicle.Cabin.Door.Row1.DriverSide.IsAjar: not in the catalogue']
    assert planted(lambda r: r['states'][row].pop('between')) == [f'{roof}: a position says what is between its ends, and nothing else does']
    assert planted(lambda r: r['states'][row].update(between='tilted')) == ["window, here: ['ajar', 'closed', 'opened', 'tilted']: no words of car_standing/standing_at"]
    lamp = next(i for i, x in enumerate(READINGS['states']) if 'sphere' not in x)
    assert planted(lambda r: r['states'][lamp].update(sphere='outside')) == ['exterior_lighting, outside: car_standing/condition_of is no port of a family by class and place']
    assert planted(lambda r: r['states'].append(dict(r['states'][0], at=at, sphere='beside'))) == [f'{door}: in two places']


def test_who_sits_where_is_no_event():
    assert not [p for p in paths(READINGS) if '.Seat.' in p]


if __name__ == '__main__':
    print('\n'.join(paths(READINGS)))
