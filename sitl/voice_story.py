"""EXPERIMENTAL: a run with the voice loop, told as a short story (its events.jsonl, in order)."""
import json
import sys


def story(path, title):
    out = ['# ' + title, '']
    for line in open(path):
        r = json.loads(line)
        if r.get('dialogue', {}).get('by') == 'nina':
            c = r['dialogue']
            out.append('- beat %d. *Nina reads the moment:* %s → %s.' % (
                r['k'], json.dumps(c['proposal']['args'], sort_keys=True), c['verdict']['outcome']))
        elif 'utterance' in r:
            u = r['utterance']
            src = {'voice': ' (a wish Nina passed on)', 'voice-card': ' (through her voice\'s card call)'}.get(u.get('origin'), '')
            got = u.get('atom') or 'no request understood: %s' % u.get('why')
            out.append('- beat %d. **Host%s:** "%s"  → *intent:* `%s`' % (u['k'], src, u['text'], got))
        elif isinstance(r.get('gate'), dict) and r['gate'].get('deed'):
            g = r['gate']
            out.append('- beat %d. *Her ontology on "%s %s":* %s → %s.' % (g['k'], g['deed'], g['class'],
                       str(g.get('decision', '')).replace('_', ' '), g.get('acted')))
        elif r.get('hers') == 'edge':
            out.append('- beat %d. *The world:* %s became **%s** here.' % (r['k'], r['became'][0], r['became'][2]))
        elif r.get('hers') == 'propose':
            out.append('- beat %d. *Her ontology proposes* **%s %s** (%s).' % (r['k'], r['deed'], r['class'], r.get('acted')))
        elif 'card' in r and 'voice' in r and 'run_end' not in r:
            c = r['card']
            out.append('- beat %d. **%s** (card `%s`)' % (r['k'], 'A choice is offered; the director goes on' if r.get('mode') == 'async'
                       else 'A choice is held', c.get('id')))
            out.append('  - *what it is about:* ' + '; '.join(c['context']))
            out.append('  - *options from her rules:* ' + ' | '.join(o['words'] for o in c['options']))
            for turn in r['voice']:
                who = 'Nina' if 'nina' in turn else 'Host'
                said = turn.get('nina') if 'nina' in turn else next(v for x, v in turn.items() if x not in ('ms',))
                extra = ''
                if turn.get('chosen'):
                    extra = '  → *chose* `%s`' % turn['chosen']
                if turn.get('blocked'):
                    extra += '  → *blocked by the hook:* %s' % turn['blocked']
                if turn.get('error'):
                    extra += '  → *error:* %s' % turn['error'][:120]
                out.append('  - **%s:** "%s"%s  *(%.1f s)*' % (who, said, extra, (turn.get('ms') or 0) / 1000))
            if r.get('told'):
                out.append('  - *passed to the home for the next beat:* ' + '; '.join('"%s"' % w for w in r['told']))
            if not r.get('answer'):
                out.append('  - *no answer: the card stays open*' if r.get('mode') == 'async' else '  - *no answer: the choice stays held*')
        elif 'run_end' in r:
            out.append('- beat %d. *Her voice finishes the run begun at beat %d; steered into it: %s (landed %s, too late %s)*' % (
                r['k'], r['since'], ', '.join(r.get('steered') or []) or 'nothing', r.get('landed', 0), r.get('leftover', 0)))
            out.append('  - **Nina:** "%s"%s' % (r.get('nina'), ('  → *chose* `%s`' % r['chosen']) if r.get('chosen') and not r.get('voice') else ''))
            if r.get('card_after'):
                out.append('  - *%s: the card is asked on its own*' % r['card_after'])
            for turn in r.get('voice') or []:
                who = 'Nina' if 'nina' in turn else 'Host'
                said = turn.get('nina') if 'nina' in turn else next(v for x, v in turn.items() if x not in ('ms',))
                extra = ('  → *chose* `%s`' % turn['chosen']) if turn.get('chosen') else ''
                out.append('  - **%s:** "%s"%s  *(%.1f s)*' % (who, said, extra, (turn.get('ms') or 0) / 1000))
        elif 'card' in r and r.get('steered'):
            c = r['card']
            out.append('- beat %d. **A choice is offered while she is talking**: card `%s` reaches her run by pi\'s Steer' % (r['k'], c['id']))
            out.append('  - *what it is about:* ' + '; '.join(c['context']))
            out.append('  - *options from her rules:* ' + ' | '.join(o['words'] for o in c['options']))
        elif 'speak' in r and r.get('concurrent'):
            out.append('- beat %d. **Host (to Nina):** "%s"  *(her voice answers while the beat goes on)*' % (r['k'], r['speak']))
        elif 'card_withdrawn' in r:
            reason = ('the ' + ' and the '.join(r['ended']) + ' ended' if r.get('ended')
                      else '%s is no longer %s' % tuple(r['cause']))
            out.append('- beat %d. *Her rules withdraw the offer* (card `%s`): %s.' % (
                r['k'], r['card_withdrawn'], reason))
            if r.get('nina'):
                out.append('  - **Nina:** "%s"' % r['nina'])
        elif 'speak' in r:
            out.append('- beat %d. **Host (to Nina):** "%s"' % (r['k'], r['speak']))
            out.append('  - **Nina:** "%s"%s' % (r.get('nina'), ('  → *chose* `%s`%s' % (r['chosen'], (' on the open card `%s`' % r['card']) if r.get('card') else '')) if r.get('chosen') else ''))
            if r.get('told'):
                out.append('  - *passed to the home for the next beat:* ' + '; '.join('"%s"' % w for w in r['told']))
            for c in r.get('calls') or []:
                out.append('  - *her voice calls the %s card:* `%s`' % (c.get('domain'), json.dumps({x: v for x, v in c.items() if x != 'domain'})))
        elif 'voice_news' in r:
            out.append('- beat %d. *News to her voice:* %s' % (r['k'], '; '.join(r['voice_news'])))
            if r.get('nina'):
                out.append('  - **Nina:** "%s"' % r['nina'])
            if r.get('person'):
                out.append('  - **Host:** "%s"' % r['person'])
                out.append('  - **Nina:** "%s"' % r.get('nina2'))
            if r.get('told'):
                out.append('  - *passed to the home for the next beat:* ' + '; '.join('"%s"' % w for w in r['told']))
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    print(story(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'A run with the voice loop'))
