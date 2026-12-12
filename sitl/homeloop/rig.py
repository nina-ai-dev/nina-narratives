#!/usr/bin/env python3
"""A throwaway Home Assistant for the closed loop, in Docker, never the house's: the fake integration
(evaluation/homebench/ha: devices, entities, areas, floors, as Home Assistant models them) with a made-up household,
its owner and token made here, its MCP server set up.

    python3 sitl/homeloop/rig.py up DIR [--port 8124]     # DIR/config, DIR/token (the token's file; never printed)
    python3 sitl/homeloop/rig.py down DIR

Then: python3 sitl/homeloop/cases.py --ha http://127.0.0.1:8124 --token DIR/token
"""
import argparse
import json
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
INTEGRATION = HERE.parents[1] / 'evaluation/homebench/ha/custom_components/homebench'
NAME = 'homeloop-ha'
IMAGE = 'ghcr.io/home-assistant/home-assistant:stable'


def household():
    """A made-up house of two floors in the fake integration's terms (HomeBench's home_status, and floors)."""
    def n(v, lo, hi):
        return {'value': v, 'lowest': lo, 'highest': hi}

    def o(v, opts):
        return {'value': v, 'options': opts}
    home = {
        'living_room': {
            'light': {'state': 'off', 'attributes': {'brightness': n(50, 0, 100), 'color': {'value': [255, 255, 255]}}},
            'air_conditioner': {'state': 'off', 'attributes': {
                'temperature': n(24, 16, 30), 'mode': o('cool', ['cool', 'heat', 'dry']),
                'fan_speed': o('low', ['low', 'medium', 'high']), 'swing': o('off', ['off', 'vertical'])}},
            'heating': {'state': 'off', 'attributes': {'temperature': n(20, 5, 30), 'mode': o('fan_only', ['fan_only', 'auto'])}},
            'fan': {'state': 'off', 'attributes': {'speed': o('low', ['low', 'high'])}},
            'air_purifiers': {'state': 'off', 'attributes': {'fan_speed': o('low', ['low', 'high']), 'mode': o('sleep', ['sleep', 'auto'])}},
            'curtain': {'state': 'closed', 'attributes': {'degree': n(0, 0, 100)}},
            'media_player': {'state': 'off', 'attributes': {'volume': n(20, 0, 100)}},
            'aromatherapy': {'state': 'off', 'attributes': {'intensity': n(3, 1, 5), 'interval': n(30, 10, 120)}}},
        'kitchen': {
            'light': {'state': 'off', 'attributes': {'brightness': n(50, 0, 100)}},
            'water_heater': {'state': 'off', 'attributes': {'temperature': n(50, 30, 75)}},
            'trash': {'state': 'full', 'attributes': {}}},
        'garage': {'garage_door': {'state': 'closed', 'attributes': {}}},
        'bedroom': {
            'light': {'state': 'off', 'attributes': {}},
            'humidifier': {'state': 'off', 'attributes': {'intensity': n(40, 0, 100)}},
            'dehumidifiers': {'state': 'off', 'attributes': {'intensity': n(50, 0, 100), 'mode': o('dry', ['dry', 'sleep'])}},
            'blinds': {'state': 'closed', 'attributes': {'degree': n(0, 0, 100)}}},
        'study': {'light': {'state': 'off', 'attributes': {'brightness': n(50, 0, 100)}}}}
    return {'home_id': 1, 'home_status': home,
            'floors': {'Ground': ['living_room', 'kitchen', 'garage'], 'Upper': ['bedroom', 'study']}}


def http(url, body=None, token=None, method=None):
    h = {'Content-Type': 'application/json'}
    if token:
        h['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(url, None if body is None else json.dumps(body).encode(), h, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        t = r.read().decode()
    return json.loads(t) if t.strip() else None


def up(d, port):
    d = Path(d).resolve()
    cfg = d / 'config'
    if cfg.exists():
        sys.exit('%s exists: rig.py down %s first' % (cfg, d))
    (cfg / 'custom_components').mkdir(parents=True)
    shutil.copytree(INTEGRATION, cfg / 'custom_components/homebench', ignore=shutil.ignore_patterns('__pycache__'))
    (cfg / 'configuration.yaml').write_text('default_config:\nhomebench:\n')
    (cfg / 'homebench').mkdir()
    (cfg / 'homebench/homes.jsonl').write_text(json.dumps(household()) + '\n')
    subprocess.run(['docker', 'run', '-d', '--name', NAME, '-p', '127.0.0.1:%d:8123' % port, '-v', '%s:/config' % cfg, IMAGE],
                   check=True, stdout=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d' % port
    for _ in range(90):
        try:
            http(url + '/api/onboarding')
            break
        except (urllib.error.URLError, OSError, ValueError):
            time.sleep(2)
    else:
        sys.exit('Home Assistant did not start')
    # its owner: a test account of this throwaway instance; the password is random and kept nowhere
    cid = url + '/'
    code = http(url + '/api/onboarding/users', {'client_id': cid, 'name': 'homeloop', 'username': 'homeloop',
                                                'password': secrets.token_urlsafe(24), 'language': 'en'})['auth_code']
    form = urllib.parse.urlencode({'grant_type': 'authorization_code', 'code': code, 'client_id': cid}).encode()
    with urllib.request.urlopen(urllib.request.Request(url + '/auth/token', form), timeout=60) as r:
        access = json.loads(r.read())['access_token']
    sys.path.insert(0, str(HERE))
    from ha import HA
    token = HA(url, access).ws({'type': 'auth/long_lived_access_token', 'client_name': 'homeloop', 'lifespan': 30})[0]
    (d / 'token').write_text(token)
    (d / 'token').chmod(0o600)
    for step in ('core_config', 'analytics'):
        try:
            http(url + '/api/onboarding/' + step, {}, token)
        except urllib.error.HTTPError:
            pass
    try:
        http(url + '/api/onboarding/integration', {'client_id': cid, 'redirect_uri': cid}, token)
    except urllib.error.HTTPError:
        pass
    # the MCP server (a config entry), with every API it offers
    flow = http(url + '/api/config/config_entries/flow', {'handler': 'mcp_server', 'show_advanced_options': False}, token)
    if flow.get('type') == 'form':
        field = next((f for f in flow.get('data_schema') or [] if f.get('name') == 'llm_hass_api'), None)
        apis = [o[0] if isinstance(o, list) else o.get('value', o) for o in (field or {}).get('options') or []] or ['assist']
        flow = http(url + '/api/config/config_entries/flow/' + flow['flow_id'], {'llm_hass_api': apis}, token)
    print('mcp server: %s' % flow.get('type'))
    for _ in range(30):
        try:
            http(url + '/api/services/homebench/load', {'home_id': 1}, token)
            break
        except urllib.error.HTTPError:
            time.sleep(2)
    print('up: %s, token in %s' % (url, d / 'token'))


def down(d):
    subprocess.run(['docker', 'rm', '-f', NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cfg = Path(d).resolve() / 'config'
    if cfg.exists():        # Home Assistant in Docker writes as root: removed by a container of the same image
        subprocess.run(['docker', 'run', '--rm', '-v', '%s:/d' % cfg.parent, '--entrypoint', 'rm', IMAGE, '-rf', '/d/config', '/d/token'],
                       stdout=subprocess.DEVNULL)
    print('down')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=['up', 'down'])
    ap.add_argument('dir')
    ap.add_argument('--port', type=int, default=8124)
    a = ap.parse_args()
    up(a.dir, a.port) if a.what == 'up' else down(a.dir)


if __name__ == '__main__':
    main()
