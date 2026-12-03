"""EXPERIMENTAL: the voice loop in the SITL. A held card goes to Nina's voice (sitl/voice: a pi-core agent, Flash via
OpenRouter), a simulated person answers in free speech (a local model playing the scenario's person, who never sees
the option ids), and her `choose` answers the card. A wish she passes on (`tell_home`) becomes an utterance at the next
beat (the loop's second step), and what the home did comes back to her as NEWS."""
import json
import subprocess
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Voice:
    def __init__(self, model=None, env=None):
        cmd = [str(HERE / 'voice' / 'voice')] + (['-model', model] if model else [])
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)

    def _ask(self, req):
        self.p.stdin.write(json.dumps(req) + '\n')
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def cards(self, specs):
        return self._ask({'op': 'cards', 'cards': specs})

    def home(self, lines):
        return self._ask({'op': 'home', 'lines': lines})

    def card(self, card):
        return self._ask({'op': 'card', 'card': card})

    def hear(self, text):
        return self._ask({'op': 'hear', 'text': text})

    def news(self, text):
        return self._ask({'op': 'news', 'text': text})

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()


def card_specs(workspace, members, manifests):
    """Each member's intent card (intent.yaml) as a tool for her voice: the verbs an enum, the slots strings."""
    import yaml
    out = []
    for n in members:
        f = Path(workspace) / n / (((manifests[n].get('intent') or {}).get('spec')) or 'intent.yaml')
        if not f.exists():
            continue
        c = yaml.safe_load(f.read_text()) or {}
        verbs = [v['verb'] for v in c.get('verbs') or []]
        if not verbs:
            continue
        props = {'intent': {'type': 'string', 'enum': verbs,
                            'description': '; '.join('%s: %s' % (v['verb'], v.get('meaning', '')) for v in c['verbs'])}}
        for slot, ty in (c.get('slots') or {}).items():
            props[slot] = {'type': 'string' if ty not in ('integer', 'number') else ty}
        desc = ' '.join((c.get('persona') or '').split())[:300] or 'the %s card' % n
        out.append({'name': n, 'description': 'The home\'s %s card. %s' % (n, desc),
                    'parameters': {'type': 'object', 'properties': props, 'required': ['intent']}})
    return out


class Person:
    """The scenario's person, played by a local model (ollama) from their `persona`; deterministic (temperature 0)."""

    def __init__(self, name, persona, model='gpt-oss:20b'):
        self.name, self.persona, self.model, self.heard = name, persona, model, []

    def reply(self, said):
        self.heard.append({'role': 'user', 'content': said})
        system = ('You play a person at home, talking with Nina, the home companion. ' + self.persona +
                  ' Answer what Nina just said in one short spoken sentence, in your own words, as people talk at '
                  'home. Do not repeat her phrasing. Output only your words.')
        body = {'model': self.model, 'stream': False, 'options': {'temperature': 0, 'seed': 1}, 'think': 'low',
                'messages': [{'role': 'system', 'content': system}] + self.heard[-6:]}
        req = urllib.request.Request('http://127.0.0.1:11434/api/chat', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        t = time.time()
        with urllib.request.urlopen(req, timeout=180) as r:
            text = json.load(r)['message']['content'].strip().strip('"')
        self.heard.append({'role': 'assistant', 'content': text})
        return text, int((time.time() - t) * 1000)


def converse(voice, person, card, home, turns=3):
    """One card's conversation: Nina asks, the person answers, until she chooses (or the turns run out)."""
    voice.home(home)
    talk, told = [], []
    r = voice.card(card)
    talk.append({'nina': r.get('say'), 'ms': r.get('ms'), 'error': r.get('error')})
    for _ in range(turns):
        if not r.get('say'):
            break
        words, ms = person.reply(r['say'])
        talk.append({person.name: words, 'ms': ms})
        r = voice.hear(words)
        told += r.get('told') or []
        told += [dict(c, card=True) for c in r.get('calls') or []]
        talk.append({'nina': r.get('say'), 'ms': r.get('ms'), 'chosen': r.get('chosen') or None,
                     'blocked': r.get('blocked'), 'error': r.get('error')})
        if r.get('chosen'):
            return r['chosen'], talk, told
    return None, talk, told
