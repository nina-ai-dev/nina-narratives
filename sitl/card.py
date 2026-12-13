"""EXPERIMENTAL: the card a person sees at an interactive choice point (sitl/interact.py's menu, one step later).

A raw event menu is unfair to a person: what the choice is about stays outside. A card holds:
  context   the state the choice is about, in words (the facts the REPL's `state` would show, filtered)
  question  what Nina asks
  options   one per enabled event, in words; the event name stays the answer's key
The options always use the rules' own words so that each label describes the event it selects. A small model
(e.g. gpt-oss:20b via Ollama) can reword the question. Deployment would carry the card through the voice model
(Gemini Live) and bring the answer back as an utterance. The SITL's person answers it directly.
"""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ontology'))
import units  # noqa: E402  (her units' files: ontology/units.py)
WORDS = {  # the context's facts, in words
    'at': '{0} is going on {1}', 'became': '{0} became {2} {1}', 'level_is': '{0} is {2} {1}', 'part': 'it is {0}',
    'because': 'the {0} makes {1} {2}', 'going': '{0} goes on', 'on': '{0} goes on', 'alert': 'the {0} must not be left: {1} is {2}',
    'why': '{0} is {1} here', 'offer_cause': 'what I offer is for {0} being {1}', 'cause': 'the {2} makes {0} {1} {3}', 'remedy_active': 'the {3} makes {1} {2} {4}',
}


def docs():
    out = {}
    for f in [Path(p) for p in units.files(str(ROOT / 'ontology'))] + sorted((ROOT / 'experiments/interactive').glob('*.llp')):
        lines = f.read_text().splitlines()
        for i, line in enumerate(lines):
            m = re.match(r'\s*(?:qui\s+)?([a-z_][a-z0-9_]*)\s*\[', line)
            if m and i and lines[i - 1].strip().startswith('%%'):
                out.setdefault(m.group(1), lines[i - 1].strip()[2:].strip())
    return out


def fact(atom):
    m = re.match(r'(\w+)\((.*)\)$', atom)
    if not m:
        return atom.replace('_', ' ')
    pred, args = m.group(1), [a.replace('_', ' ').replace('here', 'here').strip() for a in m.group(2).split(',')]
    return WORDS.get(pred, pred + ' {0}').format(*args, *([''] * 3)).strip()


def option_words(name, D):
    base = name.split('[')[0]
    args = dict(kv.split('=') for kv in re.findall(r'(\w+=\w+)', name[len(base):]))
    if base == 'choose_remedy':
        return '%s the %s' % (args.get('E', '?'), args.get('K', '?').replace('_', ' '))
    doc = D.get(base, base.replace('_', ' '))
    return re.sub(r'\{(\w+)\}', lambda m: args.get(m.group(1), m.group(1)).replace('_', ' '), doc)


def plain(menu, D=None):
    D = D or docs()
    ctx = [fact(a) for a in menu['state']]
    opts = [{'id': n, 'words': option_words(n, D), 'prior': round(w, 3)} for n, w in menu['options']]
    q = 'There is something I could do about it. Which would you like?'
    return {'context': ctx, 'question': q, 'options': opts, 'by': 'rules'}


def reworded(menu, model, persona=None, timeout=120):
    """Reword the question and keep the rule-generated choices."""
    card = plain(menu)
    system = ('You are Nina, a warm, concise home companion who lives with the person. From the facts, say in one short '
              'sentence what you noticed and why, then ask which option they would like. '
              'The options are shown separately in the rules’ words. Answer with JSON only: '
              '{"question": "..."}.\n' + (persona or ''))
    user = json.dumps({'facts': card['context'], 'options': [o['words'] for o in card['options']]})
    body = {'model': model, 'stream': False, 'format': 'json', 'options': {'temperature': 0, 'seed': 1}, 'think': 'low',
            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
    t = time.time()
    try:
        req = urllib.request.Request('http://127.0.0.1:11434/api/chat', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            got = json.loads(json.load(r)['message']['content'])
    except Exception as e:                   # no model, no JSON: the plain card stands
        return dict(card, refused='model: %s' % str(e)[:80])
    question = got.get('question') if isinstance(got, dict) else None
    if not isinstance(question, str) or not question.strip():
        return dict(card, refused='the model did not return a question')
    return dict(card, question=question.strip(), by=model, ms=int((time.time() - t) * 1000))


def show(card):
    lines = ['  [context] ' + '; '.join(card['context'])] if card['context'] else []
    lines.append('  Nina: ' + card['question'])
    lines += ['    %d. %s' % (n, o['words']) for n, o in enumerate(card['options'], 1)]
    return '\n'.join(lines)
