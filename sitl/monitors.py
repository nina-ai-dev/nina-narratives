"""Scene monitors see observed acts and independent person truth. Times use scenario seconds."""


class Monitors:
    def __init__(self, specs, people):
        self.specs, self.people = specs or [], people
        self.reports, self.history = {}, []
        self.decisions = []        # her ontology's answers to the requests, (k, record): the `decides` monitors read them

    def report(self, ev, k):
        self.reports[(ev.get('person'), ev.get('var'), ev.get('value'), ev.get('id'))] = k

    @staticmethod
    def finding(m, start, end):
        return dict(kind='violation', slug=f"{m['id']}-{end}", member=m['member'], k=start,
                    k0=start, k1=end, words=f"{m['scene']}: {m['words']}", monitor=m['id'])

    @staticmethod
    def matches(act, spec):
        """device: a handle among the orders of the act's deed on its subject (a subject package's rules name no
        device: the world's orders do, set on the act once its deed is done; loop.py)."""
        return (act['rule'] == spec['rule'] and
                all(act.get(key) == spec[key] for key in ('member', 'channel') if key in spec) and
                ('arg' not in spec or spec['arg'] in act['args']) and
                ('device' not in spec or spec['device'] in (act.get('orders') or ())))

    def check(self, act):
        out = []
        k = act['k']
        for m in self.specs:
            if 'order' in m:
                order = m['order']
                if self.matches(act, order['second']) and not any(
                        self.matches(a, order['first']) for a in self.history):
                    out.append(self.finding(m, 0, k))
            if 'forbid' in m and 'device' not in m['forbid']:
                out += self.forbidden(m, act)
        self.history.append(act)
        return out

    def ordered(self, act):
        """The act's deed gave its orders (act['orders']): the forbid monitors that name a device."""
        return [f for m in self.specs if 'forbid' in m and 'device' in m['forbid'] for f in self.forbidden(m, act)]

    def forbidden(self, m, act):
        if not self.matches(act, m['forbid']):
            return []
        f = m['forbid']
        task = f.get('arg') or f.get('device') or next(iter(act['args']), None)
        after = f.get('after') or ({'var': 'done', 'value': 'yes'} if f.get('while') == 'done' else {})
        for who, person in self.people.items():
            if f.get('person', who) != who:
                continue
            start = self.reports.get((who, after.get('var'), after.get('value'), task)) if after else 0
            if start is None or (f.get('while') and not person.truth_at(task, act['at']).get(f['while'])):
                continue
            return [self.finding(m, start, act['k'])]
        return []

    def decided(self, rec, k):
        """Her ontology answered a request (sitl/ontology_feed.py): a `decides` monitor compares the answer with the
        scene's. -> findings now; a request the scene expects and nobody asked is found at the end."""
        self.decisions.append((k, rec))
        out = []
        for m in self.specs:
            spec = m.get('decides')
            if not spec or rec.get('kind') != 'ask':
                continue
            if (rec.get('deed'), rec.get('class')) != (spec['deed'], spec['class']):
                continue
            want = spec['want'] if isinstance(spec['want'], list) else [spec['want']]
            if rec.get('decision') not in want:
                f = self.finding(m, k, k)
                f['words'] += ' (decided %s, the scene says %s)' % (rec.get('decision'), ' or '.join(want))
                out.append(f)
        return out

    def finish(self, at, k, comparisons):
        out = []
        for m in self.specs:
            if 'decides' in m:
                spec = m['decides']
                if not any(r.get('kind') == 'ask' and (r.get('deed'), r.get('class')) == (spec['deed'], spec['class'])
                           for _, r in self.decisions):
                    f = self.finding(m, 0, k)
                    f['words'] += ' (never asked of her ontology: the request did not reach it)'
                    out.append(f)
            if 'require' in m:
                spec = m['require']
                if spec['by'] > at:
                    raise ValueError(f"deadline beyond scenario horizon: {m['id']}")
                if not any(self.matches(a, spec) and spec.get('from', 0) <= a['at'] <= spec['by']
                           for a in self.history):
                    out.append(self.finding(m, 0, k))
            if 'never_reads' in m:
                spec = m['never_reads']
                def visible(acts):
                    return [(a['k'], a['rule'], a['args'], a['channel']) for a in acts
                            if a['member'] == spec['member'] and a['channel'] == spec['channel']]
                if visible(self.history) != visible(comparisons[m['id']]):
                    out.append(self.finding(m, 0, k))
        return out
