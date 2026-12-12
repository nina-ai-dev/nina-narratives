"""The home as an instance of the lifted domain (methodology/HOME-MODEL.md §5-§6; metis-lang spec 12): the names as
the members of the abstract types, the topology and what each device is and can do as static facts. Generated, never
edited; built beside a copy of the lifted source (an include is read from the including file's directory).
"""
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import kinds as K

HERE = Path(__file__).resolve().parent
LIFTED = HERE / 'home_devices.llp'


def metisc():
    for p in (os.environ.get('METISC'), HERE.parents[2] / 'perotheia-packages/metis-lang/src/metisc',
              Path.home() / 'repo/perotheia-packages/metis-lang/src/metisc'):
        if p and Path(p).is_file():
            return str(p)
    raise SystemExit('metisc is not found: set METISC')


def text(home, includes=()):
    """The instance's source. Each abstract type gets its standing members: a device named that the home lacks
    (no_device), a setting likewise, the room of a device with no area (nowhere). `includes`: what a composition
    asks of its members (its capacity, its interface), by their paths from the instance."""
    out = ['% GENERATED from Home Assistant\'s registries by sitl/homeloop/instance.py: do not edit.',
           'catalog home 1.', 'include "home_devices.llp".', *('include "%s".' % i for i in includes),
           'type floor {%s}.' % ' '.join([*home['floors'], 'no_floor']),
           'type room {%s}.' % ' '.join([*home['rooms'], 'nowhere', 'no_room']),
           'type device {%s}.' % ' '.join([*home['devices'], 'no_device']),
           'type setting {%s}.' % ' '.join([*home['settings'], 'no_setting'])]
    for n, r in home['rooms'].items():
        if r['floor']:
            out.append('on(%s, %s).' % (n, r['floor']))
    for n, d in home['devices'].items():
        out.append('in(%s, %s).' % (n, d['room']))
        out.append('is(%s, %s).' % (n, d['kind']))
        out += ['%s(%s, %s).' % ('can' if c in d['can'] else 'lacks', n, c) for c in K.CAPABILITIES]
    for n, s in home['settings'].items():
        out.append('of(%s, %s).' % (n, s['device']))
    out += ['absent(no_device).', 'unset(no_setting).']
    return '\n'.join(out) + '\n'


def build(home, out, includes=()):
    """Write the home's build directory (home.llp, the lifted source, home.map.json) and ground it with metisc:
    {dir, program, hash, events, seconds}."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    src = text(home, includes)
    shutil.copyfile(LIFTED, out / LIFTED.name)
    (out / 'home.llp').write_text(src)
    h = hashlib.sha256(LIFTED.read_bytes() + src.encode()).hexdigest()[:12]
    (out / 'home.map.json').write_text(json.dumps({**home, 'instance': h}, indent=1, sort_keys=True) + '\n')
    t0 = time.time()
    p = subprocess.run([metisc(), '--wire', str(out / 'home.llp')], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError('the home does not ground:\n' + p.stderr[-2000:])
    return {'dir': str(out), 'program': str(out / 'home.llp'), 'hash': h,
            'events': sum(1 for line in p.stdout.splitlines() if line.startswith('E')),
            'seconds': round(time.time() - t0, 3)}
