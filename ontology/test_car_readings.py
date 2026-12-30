"""The car's readings (ontology/fields/car-readings.yaml) are held to the signal set and to her own words. Each claim has
a planted fault. `python3 ontology/test_car_readings.py` prints the paths, for the token her core reads with."""
import copy
import itertools
import os
import re

import car_field
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
READINGS = yaml.safe_load(open(os.path.join(HERE, 'fields', 'car-readings.yaml')))
CATALOGUE = car_field.signals(car_field.load())


def words():
    """→ (her classes, qualities, spheres), the cabin's own among them, read off the files that state them."""
    text = ''.join(re.sub(r'%.*', '', open(os.path.join(HERE, p)).read())
                   for p in ('classes/facts.llp', 'behavior/qualities/facts.llp', 'behavior/cabin/facts.llp'))
    got = {'class': set(), 'quality': set(), 'sphere': set()}
    for name, parent, members in re.findall(r'^type (\w+)(?: < (\w+))?\s*\{([^}]*)\}', text, re.M):
        if (parent or name) in got:
            got[parent or name] |= set(members.split())
    return got['class'], got['quality'], got['sphere']


def conditions(r):
    """→ every (path, when) of the file, each place spelled out."""
    rows = r['levels'] + r['going'] + r['road'] + [c for s in r['surmise'] for c in s['all']]
    for row in rows:
        at = row.get('at') or {}
        for spot in itertools.product(*at.values()):
            yield row['path'].format(**dict(zip(at, spot))), row.get('when')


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
    return out


def paths(r):
    return sorted({p for p, _ in conditions(r)})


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


def test_who_sits_where_is_no_event():
    assert not [p for p in paths(READINGS) if '.Seat.' in p]


if __name__ == '__main__':
    print('\n'.join(paths(READINGS)))
