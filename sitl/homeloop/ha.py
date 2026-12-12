"""A running Home Assistant for the closed loop: its registries and states by its websocket API (as nina-ha-plugin's
discovery reads them, with the floor registry), a command by its MCP server's tool homeassistant__call_action, as her
carrier calls it. The same surface as fake.py. The token is read by the caller and never printed.
"""
import json
import urllib.error
import urllib.request


class HA:
    def __init__(self, url, token):
        self.url, self.token = url.rstrip('/'), token
        self.calls, self.sid, self._id = [], None, 0

    # ── the websocket API ──
    def ws(self, *messages):
        """Each message's result, over one connection."""
        from websockets.sync.client import connect
        out = []
        with connect(self.url.replace('http', 'ws', 1) + '/api/websocket', max_size=None) as c:
            json.loads(c.recv())                                    # auth_required
            c.send(json.dumps({'type': 'auth', 'access_token': self.token}))
            if json.loads(c.recv()).get('type') != 'auth_ok':
                raise RuntimeError('Home Assistant refused the token')
            for i, m in enumerate(messages, 1):
                c.send(json.dumps({'id': i, **m}))
                while True:
                    r = json.loads(c.recv())
                    if r.get('id') == i and r.get('type') == 'result':
                        break
                if not r.get('success'):
                    raise RuntimeError('%s: %s' % (m['type'], (r.get('error') or {}).get('message')))
                out.append(r.get('result'))
        return out

    def registries(self):
        floors, areas, devices, entities, states = self.ws(
            {'type': 'config/floor_registry/list'}, {'type': 'config/area_registry/list'},
            {'type': 'config/device_registry/list'}, {'type': 'config/entity_registry/list'}, {'type': 'get_states'})
        return {'floors': floors, 'areas': areas, 'devices': devices, 'entities': entities, 'states': states}

    def states(self):
        return self.ws({'type': 'get_states'})[0]

    def rename_device(self, device_id, name):
        """The owner's own name for a device, as Home Assistant's UI sets it (None: the integration's name again)."""
        self.ws({'type': 'config/device_registry/update', 'device_id': device_id, 'name_by_user': name})

    def set_state(self, entity_id, state):
        """A sensor's reading, set from outside (Home Assistant's state API): a test's presence sensor."""
        h = {'Authorization': 'Bearer ' + self.token, 'Content-Type': 'application/json'}
        urllib.request.urlopen(urllib.request.Request(self.url + '/api/states/' + entity_id,
                                                      json.dumps({'state': state}).encode(), h), timeout=30).read()

    # ── the MCP server ──
    def rpc(self, method, params=None, notify=False):
        body = {'jsonrpc': '2.0', 'method': method, 'params': params or {}}
        if not notify:
            self._id += 1
            body['id'] = self._id
        h = {'Authorization': 'Bearer ' + self.token, 'Content-Type': 'application/json',
             'Accept': 'application/json, text/event-stream'}
        if self.sid:
            h['Mcp-Session-Id'] = self.sid
        r = urllib.request.urlopen(urllib.request.Request(self.url + '/api/mcp', json.dumps(body).encode(), h), timeout=30)
        self.sid = r.headers.get('Mcp-Session-Id') or self.sid
        t = r.read().decode()
        if not t:
            return None
        if t.startswith('event:') or 'data:' in t[:20]:
            t = [line[5:] for line in t.splitlines() if line.startswith('data:')][-1]
        return json.loads(t)

    def tools(self):
        if self._id == 0:
            self.rpc('initialize', {'protocolVersion': '2025-03-26', 'capabilities': {},
                                    'clientInfo': {'name': 'homeloop', 'version': '0'}})
            self.rpc('notifications/initialized', notify=True)
        return [t['name'] for t in self.rpc('tools/list')['result']['tools']]

    def call(self, action, entity_id, data=None):
        """homeassistant__call_action {action, target: {entity_id}, data} → (done, text). Only {"success": true} is
        done: Home Assistant answers a refused action as ordinary text, {"error": …}."""
        if self._id == 0:
            self.tools()
        try:
            r = self.rpc('tools/call', {'name': 'homeassistant__call_action', 'arguments': {
                'action': action, 'target': {'entity_id': entity_id}, 'data': data or {}}})
            text = ' '.join(c.get('text', '') for c in (r.get('result') or {}).get('content') or []) or json.dumps(r.get('error'))
            try:
                done = json.loads(text).get('success') is True and not (r.get('result') or {}).get('isError')
            except (ValueError, AttributeError):
                done = False
        except (urllib.error.URLError, OSError) as e:
            done, text = False, str(e)
        self.calls.append((action, entity_id, data or {}, text))
        return done, text
