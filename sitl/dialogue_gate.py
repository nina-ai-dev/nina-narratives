"""Correlate the interpreter's proposals with the simulated floor, before agency."""
from copy import deepcopy
import json
import re


def tokens(text):
    return re.findall(r"(?:[^\W_]|')+", text.lower())


def said(words, quote):
    # Same threshold and token alphabet as nina-live dialoguegate.said (ASR tolerance).
    evidence, spoken = tokens(quote), set(tokens(words))
    return bool(evidence) and sum(word in spoken for word in evidence) >= .7 * len(evidence)


def request_intent(proposal):
    """The interpreter already picked the tool. A free-form goal uses the task-runner card."""
    if proposal['tool'] == 'tell_home':
        return dict(domain='escalate', intent='ESCALATE', goal=proposal['args']['text'])
    return dict(proposal['args'], domain=proposal['tool'])


# Member and verb from the temperament card. Its other verbs are requests.
OBSERVATIONS = frozenset({('temperament', 'MOMENT')})


def is_observation(p):
    return p.get('kind') in ('request', 'observation') and (p.get('tool'), (p.get('args') or {}).get('intent')) in OBSERVATIONS


class DialogueGate:
    def __init__(self, session, roles, record=None, current=None, submit=None):
        self.session, self.roles = session, roles
        self.record = record or (lambda *args: None)
        self.submit = submit or (lambda turn, proposal: None)
        self.current = current or (lambda card: True)
        self.turns, self.cards, self.heard = {}, {}, {}
        self.once, self.quotes = {}, {}
        self.retired = set()
        self.active = None

    def turn(self, ident, words, speaker, at):
        person = speaker if speaker in self.roles else None
        role = self.roles.get(person)
        key = f'{len(self.turns) + 1}.{ident}'
        turn = dict(id=key, live=ident, session=self.session, words=words, at=at,
                    speaker={'id': person, 'role': role if role in ('owner', 'member', 'guest') else None,
                             'evidence': 'name' if person else 'unknown'},
                    heard=[dict(card=c, generation=g, delivered=d)
                           for (c, g, who), d in self.heard.items() if who == person])
        self.turns[key] = turn
        self.active = key
        return turn

    def publish(self, card):
        key = (card['id'], card['generation'])
        if key in self.retired:
            raise ValueError(f'reused retired generation {key}')
        if key in self.cards and card != self.cards[key]:
            raise ValueError(f'changed card generation {key}')
        self.cards[key] = deepcopy(card)

    def retire(self, card):
        key = card['id'], card['generation']
        self.cards.pop(key, None)
        self.retired.add(key)

    def delivered(self, card, person, status):
        self.heard[card['id'], card['generation'], person] = status

    def judge(self, p):
        turn = self.turns.get(p.get('turn'))
        out, reason = self._check(turn, p)
        verdict = dict(outcome=out, reason=reason)
        if is_observation(p):
            p = dict(p, kind='observation')
        self.record(turn, p, verdict)
        if out == 'committed':
            self.submit(turn, p)
            if p['kind'] == 'answer':
                self.retire(self.cards[p['card'], p['generation']])
        return verdict

    def _check(self, turn, p):
        if not turn or turn['id'] != self.active:
            return 'rejected', "no person's turn"
        if is_observation(p):
            return 'committed', 'her observation'
        quote = p.get('evidence')
        if not isinstance(quote, str) or not quote.strip():
            return 'clarify', 'no evidence'
        if not said(turn['words'], quote):
            return 'rejected', 'not what was said'
        person = turn['speaker']['id']
        args = p.get('args') or {}
        if p['kind'] == 'answer':
            card_key = (p.get('card'), p.get('generation'))
            key = (turn['id'], 'answer', *card_key)
            if self.once.get(key) == p.get('option') and key in self.once:
                return 'duplicate', 'already submitted in this turn'
            card = self.cards.get(card_key)
            if not card or not self.current(card) or p.get('option') not in [o['id'] for o in card['options']]:
                return 'rejected', 'stale'
            if not turn['speaker']['role'] or person not in card['addressees']:
                return 'clarify', 'who is answering'
            if not any((h['card'], h['generation']) == card_key and h['delivered'] == 'full' for h in turn['heard']):
                return 'clarify', 'not heard'
            deed = 'choose ' + p['option']
        elif p['kind'] == 'request':
            if not turn['speaker']['role']:
                return 'clarify', 'who is answering'
            key = (turn['id'], 'request', p['tool'], json.dumps(args, sort_keys=True))
            deed = ' '.join(filter(None, (p['tool'], args.get('card'), args.get('intent'))))
        else:
            return 'rejected', 'no submission'
        if p.get('also'):
            return 'clarify', 'which step: ' + '; '.join(p['also'])
        if key in self.once:
            return 'duplicate', 'already submitted in this turn'
        q = (turn['id'], tuple(tokens(quote)))
        first = self.quotes.get(q)
        if first is not None and first != deed:
            return 'clarify', f'the same words for two deeds: {first} and {deed}'
        self.once[key] = p.get('option', True)
        self.quotes[q] = deed
        return 'committed', ''
