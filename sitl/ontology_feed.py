"""Her ontology, fed at runtime (ontology/RUNTIME.md step 1): the requests and what became of them. It only watches.

The director's own program runs in a session of its own, one question a beat (RUNTIME 1.4): the question and its
readings go in, the rules run to quiescence, the conclusions are read, and everything goes out again but the
ontology's memory (going). The legacy `--ontology` feed keeps this separate session for its recorded traces.
The `--gate` modes ask the composition's own director through its runtime host (sitl/gate.py).

Permissions are open for now (the user, 2026-12-01: a security ontology will have them): every request is asked as the
owner's, and where it really came from is kept beside it (`origin`), never shown to the rules.

For a device, the package's outcome acknowledges sending. The semantic world's numbered confirmation is the
input for noted(..). A request without a device confirmation cannot change the director's memory.

A rule's answer, no answer and a failure are three things: `no_answer` (the deed is not marked, or does not apply) is
a decline; DirectorFailed fails the act, and is never a decline.
"""
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ontology'))
import ports  # noqa: E402
from ports import words  # noqa: E402
from weights import sample  # noqa: E402
MEMORY = ('going',)
ANSWERS = ('go', 'held', 'weigh', 'doubt', 'because', 'turned_away', 'propose', 'suggest', 'alert')
ORIGINS = ('voice', 'task', 'message', 'nina', 'unknown')
OPEN_ROLE = 'owner'
# Their Metis outcomes report that a command was sent. Air and lights have world contracts today. The others
# still need a playback or device-state receipt before a successful rule can count as a physical change.
NEEDS_RECEIPT = frozenset({'air', 'lights', 'glow', 'music'})


class DirectorFailed(Exception):
    """The director did not finish its beat: a failure, not a "no" and not silence."""


class Ambiguous(ValueError):
    """One command atom is two different deeds in the ontology's terms: never guessed."""


def template(atom):
    """→ (its predicate, its arguments: a constant as itself, a slot ({device:unit}) as None)."""
    pred, _, rest = atom.replace(' ', '').partition('(')
    rest = rest[:-1] if rest.endswith(')') else rest
    return pred, [None if a.startswith('{') else a for a in rest.split(',')] if rest else []


class Skills:
    """Each package's command atoms as deeds on classes (its port, through its intent.yaml)."""

    def __init__(self, packages):
        self.spec, self.rows, self.ends = ports.skills(packages), {}, {}
        # a verb over several kinds of device (the devices card) is a deed on the class of the called device's kind:
        # each verb's (deed, class) per kind, and the card's words for its kinds (its notions: light -> lighting)
        self.kinds, self.notions = {}, {}
        for d, b in ports.of(packages).items():
            self.notions[d] = {n: c['class'] for n, c in (b.get('concepts') or {}).items()}
            for v, o in (b.get('offers') or {}).items():
                self.kinds[(d, v)] = {tuple(x) for x in o.get('kinds') or [[o['deed'], o['class']]]}
        for d, verbs in self.spec.items():
            f = Path(packages) / d / 'intent.yaml'
            if not isinstance(verbs, dict) or not f.is_file():
                continue
            # its outcome predicates, in its own words (music says ok and no): predicate -> done | refused
            self.ends[d] = words(f).get('outcomes') or {}
            for row in words(f).get('map') or []:
                pred, args = template(row['atom'])
                what = verbs.get(row['verb'])
                what = tuple(what) if isinstance(what, list) else what
                self.rows.setdefault((d, pred), []).append((args, row['verb'], what))

    def of(self, member, atom, kind=None):
        """(deed, class), or `reads` / `replays`, or None when nothing says what it is. An atom is the row whose
        template it fills: the same predicate, and each of the row's constants in its place (cmd_air(on, {device})
        is not cmd_air(off, {device})); a slot is any argument. kind: the request's kind of device, in its card's
        words (its subject's `kind`: light), where the card has kinds: the deed its verbs do on that kind's class
        (ON on a light is begin lighting); a kind its verbs do not reach, or that the card has no word for, is
        declined (None), never guessed. A verb over kinds asked with no kind is UNKINDED: its deed has no class
        until the device's kind is known (the kind comes from the world's device: loop.py kind_named, as nina-live's
        core/kinds.go reads it from the resolved device); her rules are never asked on no class, and the gate refuses
        it, as nina-live refuses a device whose kind is undeclared (gate.py request)."""
        if isinstance(self.spec.get(member), str):
            return self.spec[member]
        pred, args = template(atom)
        rows = [(v, what) for want, v, what in self.rows.get((member, pred), [])
                if len(want) == len(args) and all(w is None or w == a for w, a in zip(want, args))]
        if kind and self.notions.get(member):
            cls = self.notions[member].get(kind)
            known = {dk for v, _ in rows for dk in self.kinds.get((member, v), ()) if cls and dk[1] == cls}
        else:
            over = bool(self.notions.get(member))
            unkinded = {what for _, what in rows if over and isinstance(what, tuple) and what[1] is None}
            known = {what for _, what in rows} - unkinded
            if unkinded and not known:
                return UNKINDED
        if len(known) > 1:
            raise Ambiguous('%s %s: %s' % (member, atom, sorted(map(str, known))))
        return known.pop() if known else None


# a verb over kinds asked with no kind (Skills.of): refused by the gate, as nina-live refuses an undeclared kind
UNKINDED = 'unkinded'


class Director:
    """The director's program in a session of its own."""

    def __init__(self, program, seed=1):
        self.program, self.seed = Path(program).resolve(), seed
        self.start = Counter()
        for a, n in re.findall(r'^#init (\S+)(?: (\d+))?', self.program.read_text(), re.M):
            self.start[a] += int(n or 1)
        self.memory = Counter()

    def beat(self, atoms):
        """→ (the rules fired, the state after). The memory changes only when the beat is finished."""
        state = self.start + self.memory + Counter(atoms)
        try:
            fired, after = sample(self.program, state, seed=self.seed)
        except (RuntimeError, ValueError, OSError) as exc:
            raise DirectorFailed(str(exc)[:200]) from exc
        rules = [name.split('[')[0] for name in fired]
        self.memory = Counter({a: n for a, n in after.items() if a.split('(')[0] in MEMORY})
        return rules, after


class Feed:
    def __init__(self, program, packages, log, seed=1):
        self.skills, self.director, self.log = Skills(packages), Director(program, seed), log
        self.open, self.was = [], {}                  # (beat, request) until it ends
        self.receipts = {}                            # command sequence -> (key, request)

    def arose(self, what, quiet=False, also=()):
        """An occasion here (a script's 'arose': somebody came in, somebody lingers), told to the director as
        arose(WHAT,here) on this beat, with quiet as a reading while it is asked (the world's quiet port in nina-live)
        and ALSO (other atoms of that beat). → what is logged: whether her rules say it now (say_now(WHAT)) or keep it
        (say_later(WHAT))."""
        rec = {'what': what, 'quiet': bool(quiet)}
        atoms = ['arose(%s,here)' % what] + (['quiet'] if quiet else []) + list(also)
        try:
            fired, after = self.director.beat(atoms)
        except DirectorFailed as e:
            return self._said('arose', rec, said=False, kept=False, why=str(e))
        return self._said('arose', rec, said=after.get('say_now(%s)' % what, 0) > 0,
                          kept=after.get('say_later(%s)' % what, 0) > 0, fired=fired)

    def noted(self, atoms):
        """Atoms the director is told on this beat (a script's 'noted': a gathering begun, ended): its memory keeps
        what is going on."""
        try:
            fired, _ = self.director.beat(list(atoms))
        except DirectorFailed as e:
            return self._said('noted_atoms', {'atoms': list(atoms)}, why=str(e))
        return self._said('noted_atoms', {'atoms': list(atoms)}, fired=fired)

    def ask(self, member, atom, origin, readings=(), request_id=None, kind=None):
        """A request, as it comes in (kind: its subject's kind of device, Skills.of). → what is logged: the deed and
        class, and the director's decision. Step 1 does nothing with it."""
        if origin not in ORIGINS:
            origin = 'unknown'
        rec = {'member': member, 'atom': atom, 'origin': origin, 'asked_as': OPEN_ROLE}
        if request_id is not None:
            rec['request'] = request_id
        try:
            what = self.skills.of(member, atom, kind)
        except Ambiguous as e:
            return self._said('ask', rec, decision='unmapped', why=str(e))
        if not isinstance(what, tuple):
            return self._said('ask', rec, decision={'reads': 'reads', 'replays': 'replays', UNKINDED: UNKINDED}.get(what, 'unmapped'))
        rec.update(deed=what[0], **{'class': what[1]})
        question = ['asked(%s,%s)' % what, 'asker(%s)' % OPEN_ROLE]
        try:
            fired, after = self.director.beat(question + list(readings))
        except DirectorFailed as e:
            return self._said('ask', rec, decision='director_failed', why=str(e))
        names = {a.split('(')[0] for a in after}
        decision = ('turned_away' if 'turned_away' in names else 'go' if 'go' in names else
                    'doubted' if 'held' in names and 'doubt' in names else
                    'held_nothing_against' if 'held' in names and 'weigh' in names else 'no_answer')
        return self._said('ask', rec, decision=decision, fired=fired,
                          concluded=sorted(a for a in after if a.split('(')[0] in ANSWERS))

    def sent(self, request_id, seq, key):
        """The fired rule consumed this request and sent a numbered command to the world."""
        for _, req in self.open:
            if req.get('request') == request_id and req['member'] in NEEDS_RECEIPT and 'deed' in req:
                self.receipts[seq] = (key, req)
                break

    def receive(self, receipt):
        """Settle a device request by the world's receipt. A sequence belongs to at most one command."""
        pending = self.receipts.pop(receipt['Seq'], None)
        if pending is None:
            return
        key, req = pending
        if key != receipt['Key']:
            self._said('ended', req, outcome='unmatched_receipt', receipt=receipt)
        elif receipt['End'] == 'confirmed':
            self.done(req, receipt=receipt)
        else:
            self._said('ended', req, outcome=receipt['End'], receipt=receipt)

    def done(self, asked, receipt=None):
        """What was asked was done: the director hears of it. Only what happened is noted."""
        if 'deed' not in asked or (asked['member'] in NEEDS_RECEIPT and receipt is None):
            return None
        rec = {k: asked[k] for k in ('member', 'atom', 'deed', 'class', 'request') if k in asked}
        if receipt is not None:
            rec['receipt'] = receipt
        try:
            fired, _ = self.director.beat(['noted(%s,%s)' % (asked['deed'], asked['class'])])
        except DirectorFailed as e:
            return self._said('noted', rec, decision='director_failed', why=str(e))
        return self._said('noted', rec, fired=fired, memory=dict(sorted(self.director.memory.items())))

    # ── what became of it: only an outcome NEW in this tick counts, and only when it is plain whose it is ──
    WAIT = 3       # beats an outcome may take

    def ends(self, member, counts):
        """(done, refused) among the member's atoms now."""
        n = Counter()
        for a, c in counts.items():
            n[self.skills.ends.get(member, {}).get(str(a).split('(')[0])] += c
        return n['done'], n['refused']

    def before(self, counts_of):
        self.was = {m: self.ends(m, counts_of(m)) for m in {r['member'] for _, r in self.open}}

    def after(self, k, counts_of):
        for m, (done0, refused0) in sorted(self.was.items()):
            mine = [r for _, r in self.open if r['member'] == m]
            done, refused = self.ends(m, counts_of(m))
            done, refused = max(done - done0, 0), max(refused - refused0, 0)
            if not done and not refused:
                continue
            self.open = [(k0, r) for k0, r in self.open if r['member'] != m]
            if (done, refused) == (len(mine), 0):
                for r in mine:
                    if m in NEEDS_RECEIPT:
                        self._said('ended', {x: r[x] for x in ('member', 'atom')}, outcome='sent')
                    else:
                        self.done(r)
            elif (done, refused) == (0, len(mine)):
                for r in mine:
                    self._said('ended', {x: r[x] for x in ('member', 'atom')}, outcome='refused')
            else:                                       # some done, some not, or too many: whose is it?
                self._said('ended', {'member': m, 'atoms': [r['atom'] for r in mine]}, outcome='unmatched',
                           done=done, refused=refused)
        late = [(k0, r) for k0, r in self.open if k - k0 >= self.WAIT]
        self.open = [(k0, r) for k0, r in self.open if k - k0 < self.WAIT]
        for _, r in late:
            self._said('ended', {x: r[x] for x in ('member', 'atom')}, outcome='none')

    def _said(self, kind, rec, **more):
        rec = dict(rec, kind=kind, **more)
        self.log(rec)
        return rec
