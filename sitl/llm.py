"""The SITL's language-model test mode: a local model in the voice model's place, judged on a person's words.

In deployment a model turns what a person says into one intent on one card ({"domain", "intent", slots}); the card's
mapper turns that into the member's command atom. A scenario's `utterance` event carries the words and, hidden from
the model, the intent a careful listener would give (`expect`). Without a model the loop uses `expect` (the oracle:
deterministic, the certified baseline). With `--llm MODEL` the model answers instead, and each utterance is scored:
the same atom, another atom, unmapped, or no JSON. The model's answer then goes on into the composition as it would in
deployment, so its mistakes have consequences the monitors see.

This mode is never part of certification: a model is not deterministic, and the book's test set is meant to be hard
(the maintainer, 2026-12-02). Its report is evidence about the model and the cards, kept beside the run.

    sitl/run.sh SCENARIO --llm gpt-oss:20b
    python3 sitl/llm_eval.py [--model gpt-oss:20b] [SCENARIO ...]      # every scenario with utterances
"""
import json
import time
import urllib.request

OLLAMA = 'http://127.0.0.1:11434'
SYSTEM_TAIL = """
## Several domains
These are the cards of several domains. Answer with exactly one JSON object and nothing else:
{"domain": "<the card's domain>", "intent": "<one of its intents>", <its slots, in the person's words>}
When nothing the person said is a request to one of these cards, answer {"intent": "UNKNOWN"}.
"""


class IntentModel:
    """One local model behind ollama's chat API, asked one utterance at a time with the cards as its system turn."""

    def __init__(self, model, system, think='low', temperature=0.0, timeout=120, seed=1):
        self.model, self.system, self.timeout = model, system + SYSTEM_TAIL, timeout
        self.opts = {'temperature': temperature, 'seed': seed}
        self.extra = {'think': think} if think else {}

    def info(self):
        with urllib.request.urlopen(OLLAMA + '/api/tags', timeout=10) as r:
            tags = json.load(r)['models']
        m = next((t for t in tags if t['name'] in (self.model, self.model + ':latest')), None)
        return {'model': self.model, 'digest': (m or {}).get('digest'), 'options': self.opts, **self.extra}

    def ask(self, words, context=()):
        """-> (the parsed JSON or None, the raw answer, milliseconds)."""
        messages = [{'role': 'system', 'content': self.system}]
        for said in context:                             # what was said before in the scene, for its references
            messages.append({'role': 'user', 'content': said})
        messages.append({'role': 'user', 'content': words})
        body = {'model': self.model, 'stream': False, 'format': 'json', 'options': self.opts,
                'messages': messages, **self.extra}
        req = urllib.request.Request(OLLAMA + '/api/chat', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        t = time.time()
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            raw = json.load(r)['message'].get('content', '')
        ms = int((time.time() - t) * 1000)
        try:
            j = json.loads(raw)
        except ValueError:
            return None, raw, ms
        return (j if isinstance(j, dict) else None), raw, ms


def cards_prompt(live):
    """The voice model's intent sections for every served card, as deployment builds them (no tool markup)."""
    from metis_agent import orchestrator as O
    return O.intent_turn(live.intents)


class Cards:
    """Each member's card mapper: an intent JSON -> the member's command atom, or why not."""

    def __init__(self, workspace, members, manifests):
        import yaml
        from metis.domain.mapper import Mapper
        from metis.domain.package import card
        self.mappers = {}
        for n in members:
            spec_name = ((manifests[n].get('intent') or {}).get('spec')) or 'intent.yaml'
            f = workspace / n / spec_name
            if f.exists():
                self.mappers[n] = Mapper(card(yaml.safe_load(f.read_text()) or {}))

    def atom(self, j):
        """-> (member, atom) or (member, None, why)."""
        if not isinstance(j, dict):
            return None, None, 'no JSON'
        verb = j.get('intent')
        d = j.get('domain')
        if verb in (None, '', 'UNKNOWN', 'CHITCHAT'):
            return d, None, 'no request (%s)' % verb
        if d not in self.mappers:
            return d, None, 'no card %r' % d
        args = {k: v for k, v in j.items() if k not in ('domain', 'intent')}
        r = self.mappers[d].map({'verb': verb, 'args': args})
        if getattr(r, 'atom', None):
            return d, r.atom, None
        return d, None, getattr(r, 'error', None) or str(r)


def score(expected, got):
    """same | other | none: the atom a careful listener gives against the model's (no request, rightly none, is same)."""
    if expected[1] is None:                    # no request in the words: the right answer is none
        return 'same' if got[1] is None else 'other'
    if got[1] is None:
        return 'none'
    return 'same' if (expected[0], expected[1]) == (got[0], got[1]) else 'other'
