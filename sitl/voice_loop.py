"""SITL voice through pi-core and a separate local model playing the person.

The dialogue gate judges Nina's proposals before the next beat receives the
committed inputs. The home reports the result back to Nina as news.
"""
import json
import select
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

from dialogue_gate import is_observation, request_intent

HERE = Path(__file__).resolve().parent


class Voice:
    def __init__(self, model=None, env=None, *, gate, addressees, replay=None, scripted=None, setup=None):
        self.gate, self.addressees = gate, list(addressees)
        self.replay, self.scripted, self.tape = replay, scripted, []
        self.pending, self.count, self.at = [], 0, 0
        self.open = self.delivered_card = self.steered_card = self.p = None
        if replay is None and scripted is None:
            self.sock, child = socket.socketpair()
            self.rpc = self.sock.makefile('rwb', buffering=0)
            try:
                cmd = [str(HERE / 'voice' / 'voice'), '-gate-fd', str(child.fileno())]
                if model:
                    cmd += ['-model', model]
                if setup:                               # her release's voice setup (sitl/voice/setup-*.json)
                    cmd += ['-setup', str(setup)]
                self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          pass_fds=(child.fileno(),), text=True, env=env)
            finally:
                child.close()

    def _trial_reply(self, req):
        """Recorded interpreter inputs for a deterministic scenario. Verdicts are always recomputed."""
        op = req['op']
        if op == 'card':
            return {'say': req['card']['question']}, []
        row = self.scripted.get(req.get('text', '')) or {}
        proposals = []
        for raw in row.get('proposals', []):
            proposal = dict(raw, turn=req.get('turn', ''), also=raw.get('also', []))
            if proposal['kind'] == 'answer' and self.open:
                proposal.update(card=self.open['id'], generation=self.open['generation'])
            proposals.append(proposal)
        return {'say': row.get('say', '')}, proposals

    def _ask(self, req):
        proposals = []

        def judge(p):
            proposals.append(p)
            v = self.gate.judge(p)
            if v['outcome'] == 'committed':
                self.pending.append((p, self.gate.turns[p['turn']]))
            return v

        if self.replay is not None:
            row = self.replay.pop(0)
            if json.dumps(req, sort_keys=True) != json.dumps(row['request'], sort_keys=True):
                raise ValueError(f'voice replay request changed: {req}')
            raw = row['response']
            for p in row['proposals']:
                judge(p)
        elif self.scripted is not None:
            raw, inputs = self._trial_reply(req)
            for p in inputs:
                judge(p)
        else:
            self.p.stdin.write(json.dumps(req) + '\n')
            self.p.stdin.flush()
            while True:
                ready, _, _ = select.select([self.sock, self.p.stdout], [], [])
                if self.sock in ready:
                    line = self.rpc.readline()
                    if not line:
                        raise RuntimeError('voice exited before returning a dialogue verdict')
                    self.rpc.write((json.dumps(judge(json.loads(line))) + '\n').encode())
                if self.p.stdout in ready:
                    line = self.p.stdout.readline()
                    if not line:
                        raise RuntimeError('voice exited before returning a response')
                    raw = json.loads(line)
                    break
        self.tape.append(dict(request=req, response=raw, proposals=proposals))
        # The transport supplies speech. Only a committed proposal can supply an action.
        result = {k: v for k, v in raw.items() if k not in ('chosen', 'calls', 'told')}
        if req['op'] in ('cards', 'home', 'steer', 'hear_async'):
            return result
        for p, turn in self.pending:
            if p['kind'] == 'answer':
                result['chosen'] = p['option']
                if self.open:
                    self.gate.retire(self.open)
                    self.open = self.delivered_card = None
            else:
                call = request_intent(p)
                if is_observation(p):
                    call.update(by='nina', dialogue_turn=turn['id'])
                else:
                    call.update(words=turn['words'], dialogue_turn=turn['id'], speaker=turn['speaker']['id'])
                result.setdefault('calls', []).append(call)
        self.pending.clear()
        asked = req['op'] == 'card' or (req['op'] == 'wait' and self.steered_card == self.open
                                         and result.get('landed') and not result.get('leftover'))
        if self.open and asked and result.get('say') and not result.get('error'):
            self.delivered_card = self.open
            for recipient in self.open['addressees']:
                self.gate.delivered(self.open, recipient, 'full')
        if req['op'] == 'wait':
            self.steered_card = None
        return result

    def publish(self, card):
        card.setdefault('generation', card['id'])
        card.setdefault('addressees', self.addressees)
        card.setdefault('kind', 'choice')
        if self.open and self.open != card:
            self.gate.retire(self.open)
            self.delivered_card = None
        self.open = card
        self.gate.publish(card)

    def retire(self):
        if self.open:
            self.gate.retire(self.open)
        self.open = self.delivered_card = None

    def _person_turn(self, op, text, person, delivery=None, turn_id=None):
        self.count += 1
        if delivery and self.open:
            self.gate.delivered(self.open, person, delivery)
        turn = self.gate.turn(turn_id or str(self.count), text, person, self.at)
        return self._ask(dict(op=op, text=text, turn=turn['id']))

    def cards(self, specs):
        return self._ask({'op': 'cards', 'cards': specs})

    def home(self, lines):
        return self._ask({'op': 'home', 'lines': lines})

    def card(self, card):
        self.publish(card)
        self.gate.active = None
        return self._ask({'op': 'card', 'card': card})

    def hear(self, text, person, delivery=None, turn_id=None):
        return self._person_turn('hear', text, person, delivery, turn_id)

    def hear_async(self, text, person, delivery=None, turn_id=None):
        return self._person_turn('hear_async', text, person, delivery, turn_id)

    def steer(self, text=None, card=None):
        if card:
            card.setdefault('generation', card['id'])
            card.setdefault('addressees', self.addressees)
        result = self._ask({'op': 'steer', 'text': text or '', 'card': card})
        if card and result.get('steered'):
            self.publish(card)
            self.steered_card = card
        return result

    def wait(self):
        return self._ask({'op': 'wait'})

    def withdraw(self, why):
        self.retire()
        self.gate.active = None
        return self._ask({'op': 'withdraw', 'text': why})

    def news(self, text):
        self.gate.active = None
        return self._ask({'op': 'news', 'text': text})

    def close(self):
        if self.p is None:
            return
        try:
            self.p.stdin.close()
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()
            self.p.wait()
        finally:
            self.rpc.close()
            self.sock.close()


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
            if isinstance(ty, dict) and ty.get('enum'):   # a closed set: its choices, as her voice is given them
                props[slot] = {'type': 'string', 'enum': [str(v) for v in ty['enum']]}
            else:
                props[slot] = {'type': 'string' if ty not in ('integer', 'number') else ty}
        desc = ' '.join((c.get('persona') or '').split())[:300] or 'the %s card' % n
        out.append({'name': n, 'description': 'The home\'s %s card. %s' % (n, desc),
                    'parameters': {'type': 'object', 'properties': props, 'required': ['intent']}})
    return out


PERSON_MODEL = 'gpt-oss:20b'


class Person:
    """The scenario's person, played by a local model (ollama) from their `persona`; deterministic (temperature 0)."""

    def __init__(self, name, persona, model=PERSON_MODEL, lines=(), replay=None):
        self.name, self.persona, self.model, self.heard = name, persona, model, []
        self.tape, self.replay = [], replay
        self.lines = list(lines)             # a test's scripted words, said first (in order), before the model plays

    def reply(self, said, context=(), card=False):
        if self.replay is not None:
            row = self.replay.pop(0)
            if row['said'] != said:
                raise ValueError('replayed person heard different words')
            self.tape.append(row)
            return row['text'], row['ms']
        self.heard.append({'role': 'user', 'content': said})
        if self.lines and card:              # the scripted words answer a card, never small talk
            text = self.lines.pop(0)
            self.heard.append({'role': 'assistant', 'content': text})
            self.tape.append(dict(said=said, text=text, ms=0))
            return text, 0
        system = ('You play a person at home, talking with Nina, the home companion. ' + self.persona +
                  ' Answer what Nina just said in one short spoken sentence, in your own words, as people talk at '
                  'home. Do not repeat her phrasing. Output only your words.')
        if context:
            system += ('\nHere is the draft plan you can see. Reply to the current question in your own words. '
                       'Choose just one step, and leave later decisions for their own cards. '
                       'When asked to confirm a step, make your yes or no clear.\n' + '\n'.join(context))
        thinking = 'low' if self.model.startswith('gpt-oss:') else False
        body = {'model': self.model, 'stream': False, 'options': {'temperature': 0, 'seed': 1}, 'think': thinking,
                'messages': [{'role': 'system', 'content': system}] + self.heard[-6:]}
        req = urllib.request.Request('http://127.0.0.1:11434/api/chat', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        t = time.time()
        with urllib.request.urlopen(req, timeout=180) as r:
            text = json.load(r)['message']['content'].strip().strip('"')
        self.heard.append({'role': 'assistant', 'content': text})
        ms = int((time.time() - t) * 1000)
        self.tape.append(dict(said=said, text=text, ms=ms))
        return text, ms


def converse(voice, person, card, home, turns=3, share_context=False):
    """One card's conversation: Nina asks, the person answers, until she chooses (or the turns run out)."""
    voice.home(home)
    talk, told = [], []

    def record(reply):
        talk.append({'nina': reply.get('say'), 'ms': reply.get('ms'), 'chosen': reply.get('chosen') or None,
                     'blocked': reply.get('blocked'), 'error': reply.get('error')})
        told.extend(reply.get('told') or [])
        told.extend(dict(c, card=True) for c in reply.get('calls') or [])

    r = voice.card(card)
    record(r)
    if r.get('chosen'):
        talk[-1]['premature_choice'] = True
        return None, talk, told
    public = []
    if share_context:
        public = card['context']
    for _ in range(turns):
        if not r.get('say') or r.get('error'):
            break
        words, ms = (person.reply(r['say'], context=public, card=True) if share_context
                     else person.reply(r['say'], card=True))
        talk.append({person.name: words, 'ms': ms})
        r = voice.hear(words, person.name)
        record(r)
        if r.get('chosen') and not r.get('error'):
            return r['chosen'], talk, told
    return None, talk, told


def go_on(voice, person, r, turns=3):
    """A card conversation that began inside another run (the card was steered in): from her reply r, the person
    answers, until she chooses (or the turns run out)."""
    talk, told = [], []
    for _ in range(turns):
        if r.get('chosen') or not (r.get('say') or '').rstrip().endswith('?') or r.get('error'):
            break
        words, ms = person.reply(r['say'], card=True)
        talk.append({person.name: words, 'ms': ms})
        r = voice.hear(words, person.name)
        talk.append({'nina': r.get('say'), 'ms': r.get('ms'), 'chosen': r.get('chosen') or None,
                     'blocked': r.get('blocked'), 'error': r.get('error')})
        told += (r.get('told') or []) + [dict(c, card=True) for c in r.get('calls') or []]
    return r.get('chosen') or None, talk, told
