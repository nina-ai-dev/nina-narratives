"""The SITL loop: one incarnation's composition against the semantic world and simulated adapters.

    python sitl/loop.py SCENARIO.yaml [--seed N] [--out DIR]

One beat (sitl/README.md):
1. the due events (the script, the people's replies, the adapters' receipts) go into the world (device readings)
   or become contract edges (a person's words);
2. a settle gives the world's level lines, its State() for the families, and its surprises;
3. each member's host gets its lines, families and edges; the person's requests go through the intent card;
4. the composition ticks;
5. every fired rule a contract binds becomes a command (a world command event first, then the adapter);
6. the monitors compare the hidden truth with what fired, and every finding goes to the workspace feed.

A home from discovery (methodology/HOME-MODEL.md; workspaces/named): a script's `discovered` event tells the world a
provider's home; a `say` with a `subject` is a matter about it, named to the world (`focus`) before the settle, whose
frame goes to the member with the beat's lines; a fired rule whose contract adapter is a `deed` is sent to the world
(`act`) and each of its orders to the adapter; what the world saw happen (`Occurred`) comes back as a matter the next
beat. One matter at a time.

Everything in and out is logged, in order, to <out>/events.jsonl; summary.json holds the acts, findings and checks.
"""
import argparse
import copy
import json
import re
import os
import subprocess
import sys
import time
import tempfile
from itertools import zip_longest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sitl'))

from mcp_sim import HomeAssistantSim, discovery, device_command  # noqa: E402
from scope import audience, check_paths, grant_floor, local_event
from monitors import Monitors
from person_sim import Person  # noqa: E402
from project import Projector  # noqa: E402
from ontology_feed import Feed  # noqa: E402

# the home's modes that have its lights off (scenes): set, they are the world's occurrence on the home
DARK_MODES = ('night', 'away')


def selection(slots):
    """A call's slots as the world's selection, and what a set sets to which value (metis-runtime subject.go)."""
    def s(k):
        v = slots.get(k)
        return '' if v is None else str(v).strip()
    sel = {k: s(k) for k in ('device', 'room', 'floor', 'kind') if s(k)}
    home = slots.get('home')
    if home is True or str(home).strip().lower() in ('yes', 'true'):
        sel['home'] = True
    x = slots.get('except')
    out = [str(w).strip() for w in x] if isinstance(x, list) else [w.strip() for w in str(x or '').split(',')]
    if [w for w in out if w]:
        sel['except'] = [w for w in out if w]
    if not ({'device', 'room', 'floor'} & set(sel)) and not sel.get('home') and sel.get('kind'):
        sel['home'] = True                          # "all the lights": the home's of that kind
    return sel, s('what'), s('value')


WORLD_KINDS = {'ha_state', 'feed_down', 'command', 'conclude', 'set', 'settle', 'strain', 'discovered'}


class World:
    """semworld-step as a subprocess: one JSON line in, one JSON line out."""

    def __init__(self, world_map, members, log, receive=None):
        cmd = [str(ROOT / 'sitl/semworld-step/semworld-step'), '-map', str(world_map)]
        if receive is not None:
            cmd.append('-receipts')
        for name, manifest in members:
            cmd += ['-member', '%s=%s' % (name, manifest)]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.log, self.receive = log, receive

    def send(self, ev):
        self.p.stdin.write(json.dumps(ev, sort_keys=True) + '\n')
        self.p.stdin.flush()
        reply = json.loads(self.p.stdout.readline())
        out = reply.get('out') or {}
        row = {'world': ev, 'reply': {k: reply.get(k) for k in ('seq', 'ok', 'error', 'hash')},
               'surprises': out.get('Surprises') or []}
        receipts = out.get('Receipts') or []
        if receipts:
            row['receipts'] = receipts
        self.log.write(json.dumps(row, sort_keys=True) + '\n')
        if not reply['ok']:
            raise RuntimeError('world refused %s: %s' % (ev, reply['error']))
        if self.receive is not None:
            for receipt in receipts:
                self.receive(receipt)
        return reply

    def close(self):
        self.p.stdin.close()
        self.p.wait()


def contracts(world_dir):
    """(rule -> (family, command, spec), [edge specs]) from every contract."""
    rules, edges, families = {}, [], {}
    for path in sorted(world_dir.glob('*.yaml')):
        c = yaml.safe_load(path.read_text())
        families.update(c.get('families', {}))
        for name, spec in (c.get('commands') or {}).items():
            for rule in spec.get('rules') or []:
                rules[rule] = (c, name, spec)
        for e in c.get('edges') or []:
            if isinstance(e, dict) and e.get('when'):
                edges.append(dict(e, family=c['family'], consumers=c['consumers'], capability=c.get('capability')))
    return rules, edges, families


def edge_of(ev, edges, capabilities):
    """The contract edge a non-world event stands for, as (atom, contract edge), else None."""
    for e in edges:
        on = e['when']
        if on.get('kind') != ev.get('kind'):
            continue
        if any(ev.get(k) != v for k, v in on.items() if k != 'kind'):
            continue
        pred = e['pred'].split('(')[0]
        args = [str(ev[field]) for field in e.get('args', ['id'] if '(' in e['pred'] else [])]
        atom = pred + ('(' + ','.join(args) + ')' if args else '')
        if e['capability'] and e['capability'] not in capabilities:
            return None
        return atom, e
    return None


def kind_named(members, kind_of):
    """The kind of the devices the world named (members: their uids; kind_of: each discovered device's kind, in its
    card's words), when they are of one kind; else None. A verb over kinds (the devices card) is a deed on that kind's
    class: the kind is the world's, read from the device named, never from the words that named it (nina-live
    core/kinds.go: each resolved device's label). Devices of several kinds, or one whose kind is not known: None, and
    the card's verb is declined (ontology_feed.Skills.of), never asked on no class."""
    kinds = {kind_of.get(x) for x in members or ()}
    return kinds.pop() if len(kinds) == 1 and None not in kinds else None


def run(scenario_path, seed=None, out_dir=None, *, scenario=None, storage=None, llm=None, answers=None, card_answers=None, voice_records=None, dialogue_tape=None, recover_steering=True):
    sc = scenario if scenario is not None else yaml.safe_load(Path(scenario_path).read_text())
    base = Path(scenario_path).parent
    ws = (base / sc['workspace']).resolve()                     # the composition's directory
    home = (base / sc['metis_workspace']).resolve() if sc.get('metis_workspace') else ws
    scope = sc.get('incarnation')
    if scope:
        check_paths(scope, ws, (base / sc['world_map']).resolve(), home)
    home = Path(storage or home)
    comparisons = {}
    for monitor in sc.get('monitors') or []:
        if 'never_reads' not in monitor:
            continue
        spec = monitor['never_reads']
        other = copy.deepcopy(sc)
        other['scenario'] += '-' + monitor['id'] + '-control'
        other['monitors'], other['expect'] = [], []
        person = other['truth']['people'][spec['person']]
        if person[spec['field']] == spec['alternative']:
            raise ValueError('noninterference control must change the private fact')
        person[spec['field']] = spec['alternative']
        control = run(scenario_path, seed, out_dir, scenario=other, storage=home)
        comparisons[monitor['id']] = control['acts']
    m = json.loads((base / sc['world_map']).read_text())
    seed = sc.get('seed', 1) if seed is None else seed
    run_id = '%s-s%d' % (sc['scenario'], seed) + ('-llm-' + re.sub(r'[^A-Za-z0-9.]+', '_', llm) if llm else '')
    out = Path(out_dir or ROOT / 'sitl/runs') / run_id
    out.mkdir(parents=True, exist_ok=True)
    comp = yaml.safe_load((ws / 'composition.yaml').read_text())
    names = list(comp['specialists']) + [comp['direct']]
    mans = {n: yaml.safe_load((ws / n / 'domain.yaml').read_text()) or {} for n in names}
    readers = [(n, ws / n / 'domain.yaml') for n in comp['specialists'] if mans[n].get('beliefs')]

    os.environ['METIS_CATALOG'] = str(ws)                       # the workspace is the catalog root: its packages only
    if sc.get('metis_home'):
        os.environ['METIS_HOME'] = str((base / sc['metis_home']).resolve())
    import nina_world.host as nh
    nh.REGISTRY.clear()
    from metis.catalog.workspace import Workspace
    from metis_agent.runtime.feed import RuntimeFeed
    from metis_agent.service import Live
    from metis_agent.trace import NoModel
    home.mkdir(parents=True, exist_ok=True)
    workspace = Workspace(home)
    workspace.made()
    trace_dir = workspace.path('trace', run=run_id)
    trace_dir.mkdir(parents=True, exist_ok=True)
    cfg = {'v3': {'catalog': [], 'loaded': names, 'image': str(ws), 'prompt': ['../go/grammar/v3-orchestrator.txt']},
           'domains': {'tick': True, 'consult': False, 'seed': seed, 'records': None}}
    (trace_dir / 'config.yaml').write_text(yaml.safe_dump(dict(cfg, scenario=sc['scenario'])))
    cfg['trace'] = dict(dir=str(trace_dir), every=0, ring=0)
    live = Live(cfg, NoModel())
    live.handle_due = lambda *_: None
    hosts = dict(nh.REGISTRY)
    rules, edge_specs, families = contracts((base / sc['world_contracts']).resolve() if sc.get('world_contracts') else ROOT / 'interfaces/world')
    edge_preds = {e['pred'].split('(')[0]: e.get('lifetime', 'beat') for e in edge_specs}
    takes = {n: set((mans[n].get('world') or {}).get('out') or []) for n in names}
    for name, preds in takes.items():
        allowed = {e['pred'].split('(')[0] for e in edge_specs if name in e['consumers']}
        if preds - allowed:
            raise ValueError(f'{name} declares unauthorized world edges {sorted(preds - allowed)}')
    for n, h in hosts.items():
        family = families.get(n, {})
        h.retract = (set(family.get('outcomes', ())) | set(family.get('events', ()))
                     | {p for p in takes.get(n, ()) if edge_preds.get(p) == 'beat'})
        h.owned = family.get('owned', ())

    truth = sc.get('truth') or {}
    ha = HomeAssistantSim(truth.get('devices'))
    people = {name: Person(name, t) for name, t in (truth.get('people') or {}).items()}
    monitors = Monitors(sc.get('monitors'), people)
    cards = model = None          # a person's words (`utterance`): the oracle's intent, or a model's (sitl/llm.py)
    if any(e.get('kind') == 'utterance' for e in sc.get('script') or []) or sc.get('voice'):
        import llm as L
        cards = L.Cards(ws, names, mans)
        if llm:
            model = L.IntentModel(llm, L.cards_prompt(live))
    utterances, heard = [], []
    arisings, quiet_on = [], False                     # the script's occasions (kind arose) and its quiet (kind quiet)
    near_on = None                                     # somebody near her (kind near): None, not known (no reading)
    proj = Projector(m, families)
    beat_s, horizon = float(sc.get('beat_s', 5)), float(sc['horizon_s'])
    script = discovery(m, 0.0)
    kind_of = {}   # a discovered device's kind (uid -> light): a request about it is about that kind (a card over kinds)
    for e in sc.get('script') or []:
        e = dict(e)
        if e.get('kind') == 'discovered' and e.get('from'):     # a provider's home from a file: {home, states}: what it
            found = json.loads((base / e.pop('from')).read_text())   # found, then its first reading of every state
            e['home'] = found['home']
            kind_of.update({d['uid']: d['kind'] for d in found['home'].get('devices') or [] if d.get('uid') and d.get('kind')})
            script.append(e)
            script += [{'at': e['at'], 'kind': 'ha_state', 'ha': st} for st in found.get('states') or []]
            continue
        script.append(e)
    for p in people.values():
        script += p.scheduled()
    script = sorted(script, key=lambda e: e['at'])
    pending = []                                   # (at, event): replies and receipts not yet due
    acts, surprises, findings, says = [], [], [], []
    command_members = {}
    replays_next = []
    # the subject model (methodology/HOME-MODEL.md): a matter brought to a member that names no device is about a
    # subject, named to the world before the beat's settle; the world's frame of it comes back as the member's level
    # lines. One matter at a time: the subject is the home's attention.
    frame, focused = {}, None                       # member -> its frame's lines not yet given; the member in focus
    scene_except = None                             # what the person left out of the scene last asked (its `except`)
    feed = RuntimeFeed(workspace, 'sitl', domain=comp.get('name', 'home'))
    feed.start()
    feed.run_started(run_id, 'traces/' + run_id, dict(scenario=sc['scenario'], seed=seed))
    k = 0
    waiting_floors = []
    evidence = {}
    channel = 'hall'
    tasks = sorted({h['task'] for p in people.values() for h in p.t.get('hands') or []})
    truth_log = (trace_dir / 'truth.jsonl').open('w')     # the hidden truth per beat, for the triage (spec 20 §4)
    with (out / 'events.jsonl').open('w') as log:
        header = {'sitl': 1, 'scenario_file': os.path.relpath(Path(scenario_path).resolve(), ROOT),
                  'scenario': sc, 'seed': seed, 'image': live.image.hash}
        if llm:
            header['llm'] = llm
        if sc.get('voice') and recover_steering:
            header['recover_steering'] = True
        log.write(json.dumps(header) + '\n')
        onto = None                                    # her ontology's feed (RUNTIME step 1): off unless the scenario says
        if sc.get('ontology'):
            program = ws / comp['direct'] / mans[comp['direct']]['program']
            if 'ontology.llp"' not in program.read_text():
                raise ValueError('ontology: %s does not include it' % comp['direct'])
            def told(rec):
                log.write(json.dumps({'ontology': rec, 'k': k}, sort_keys=True) + '\n')
                for f in monitors.decided(rec, k):
                    findings.append(f)
                    feed.finding(f)
            onto = Feed(program, ws, told, seed)
        gate = hers = None
        if sc.get('gate'):
            import gate as G
            from ontology_feed import Skills
            if comp['direct'] not in hosts:
                raise ValueError('gate: the director %s has no host to take questions through' % comp['direct'])
            def gated(rec):
                log.write(json.dumps(rec, sort_keys=True) + '\n')
                if rec.get('hers') == 'propose':
                    if 'no card' in str(rec.get('acted')):   # nothing in this home carries it out
                        news.append('the %s was chosen, but no device in this home can %s it: a person would have to '
                                    '(e.g. by hand)' % (rec.get('class'), rec.get('deed')))
                    else:
                        news.append('the home will %s the %s (%s)' % (rec.get('deed'), rec.get('class'), rec.get('acted')))
                elif isinstance(rec.get('gate'), dict) and rec['gate'].get('acted'):
                    g = rec['gate']
                    news.append('%s %s: %s' % (g.get('deed'), g.get('class'), g.get('acted')))
                if isinstance(rec.get('gate'), dict):
                    for f in monitors.decided(rec['gate'], k):
                        findings.append(f)
                        feed.finding(f)
            gate = G.Gate(live, comp['direct'], Skills(ws), ROOT, sc['gate'], gated, people)
            if cards is None:
                import llm as L
                cards = L.Cards(ws, names, mans)
            hers = G.Hers(live, comp['direct'], ws, cards, gated, people, sc['gate'])
            hers.start_hour = float(sc.get('start_hour', 19))
            hers.outside = dict(sc.get('outside') or {})
        ports = {}                                     # EXPERIMENTAL: the interact port (sitl/interact.py)
        import interact as I
        import card as CARD
        decls = {n: I.declared(ws, n) for n in names}
        decls = {n: d for n, d in decls.items() if d}
        for member, stages in (sc.get('interactive') or {}).items():  # the scenario may still name them (older runs)
            decls.setdefault(member, {st: {'rules': ['choose_remedy'], 'when_isolated': 'sample'} for st in stages})
        runtime = sc.get('runtime') or (
            'interactive' if sc.get('interactive') or sc.get('voice') else 'isolated')
        show = ('at', 'became', 'level_is', 'part', 'because', 'alert', 'going', 'why', 'remedy_active')
        def attach(member, stages, rules, mode):
            if mode == 'async':
                p = I.AsyncPort(member, live, stages, show=show, choices=rules)
                p.bind()
                return p
            return I.Port(member, live.agents.agents[member].repl, stages, show=show, choices=rules)
        ports, bound = I.bind(runtime, decls, attach)
        for rec in bound:
            log.write(json.dumps(dict(rec, k=0), sort_keys=True) + '\n')
        voice = speaker = None                         # EXPERIMENTAL: the voice loop (sitl/voice_loop.py)
        news, asked = [], set()
        running = None                                 # a voice run beside the beats (voice.concurrent): steered into
        async_answers, published_async = [], set()
        active_async = None
        submissions = []

        def queue_async(answer):
            nonlocal active_async
            cid, sep, option = answer.partition('/')
            member, _, _ = cid.partition(':')
            port = ports.get(member)
            if sep and getattr(port, 'mode', None) == 'async':
                async_answers.append((member, cid, tuple(option.split(','))))
                if active_async == cid:
                    active_async = None
                return cid
            return None

        def recorded_voice(key):
            rows = voice_records.get(key)
            if not rows:
                raise ValueError(f'replay: missing recorded voice event {key!r}')
            return rows.pop(0)

        def pass_card_requests(told, when, person):
            passed_on({'calls': [{x: v for x, v in w.items() if x != 'card'} for w in told if isinstance(w, dict)],
                       'told': [w for w in told if isinstance(w, str)]}, when, person)
        if sc.get('dialogue_inputs') or (sc.get('voice') and card_answers is None):
            import voice_loop as V
            from dialogue_gate import DialogueGate, is_observation, request_intent
            vc = sc.get('voice') or {}
            roles = {n: person.t.get('role') for n, person in people.items()}
            addressees = vc.get('addressees', [n for n, role in roles.items() if role == 'owner'])
            # A simulated respondent is a named fixture participant. Multiple eligible
            # speakers require an explicit floor selection for an automatic response.
            name = vc.get('person', addressees[0] if len(addressees) == 1 else None)
            t0 = (truth.get('people') or {}).get(name, {})

            def record_claim(turn, proposal, verdict):
                claim = dict(by='nina' if is_observation(proposal) else 'model',
                             turn=turn, proposal=proposal, verdict=verdict)
                # Record the sourced interpretation as a world conclusion, never the asserted deed.
                world.send(dict(at=t, kind='conclude', member='dialogue', rule='model_interpretation',
                                fact=json.dumps(claim, sort_keys=True, ensure_ascii=False), on=True))
                log.write(json.dumps(dict(dialogue=claim, k=k), sort_keys=True) + '\n')

            def valid_card(card):
                if card.get('async_by'):
                    return ports[card['async_by']].current(card['id'], hers.levels if hers else {})
                held = card.get('held_by')
                if held:
                    return ports[held].menu == card['premises']['menu']
                return True

            def enqueue_submission(turn, proposal):
                card = dialogue.cards.get((proposal.get('card'), proposal.get('generation')), {})
                submissions.append((turn, proposal, card))

            dialogue = DialogueGate(run_id, roles, record_claim, valid_card, enqueue_submission)
            if sc.get('voice'):
                # her release's voice setup (the user, 2026-12-19: "the same as release"): the scenario's voice: setup:,
                # or SITL_VOICE_SETUP for every scenario; `release` names sitl/voice/setup-personality.json
                setup = vc.get('setup') or os.environ.get('SITL_VOICE_SETUP')
                if setup == 'release':
                    setup = ROOT / 'sitl/voice/setup-personality.json'
                voice = V.Voice(vc.get('model'), gate=dialogue, addressees=addressees, setup=setup and (ROOT / setup),
                                scripted=vc.get('scripted'), replay=dialogue_tape and dialogue_tape['voice'].copy())
                speaker = V.Person(name, t0.get('persona', ''), vc.get('person_model', V.PERSON_MODEL),
                                   t0.get('lines') or (), replay=dialogue_tape and dialogue_tape['person'].copy())
        def submit_dialogue():
            # Only the dialogue gate populates submissions. The transcript is presentation.
            for turn, p, card in submissions:
                if p['kind'] == 'answer':
                    if card.get('async_by'):
                        queue_async(p['option'])
                    elif card.get('held_by'):
                        ports[card['held_by']].answer_with(p['option'])
                    # A beside-director planning query consumes its own committed choice.
                    continue
                args = request_intent(p)
                when = t + beat_s
                if p['kind'] == 'observation':
                    member, atom, *_ = cards.atom(args)
                    if atom:
                        pending.append((when, dict(at=when, kind='say', member=member, atom=atom,
                                                   origin='nina', role='nina', dialogue_turn=turn['id'])))
                    continue
                pending.append((when, dict(at=when, kind='utterance', origin='voice-card', expect=args,
                                           text=turn['words'], person=turn['speaker']['id'], dialogue_turn=turn['id'])))
            submissions.clear()

        def passed_on(r, at, person):
            """Reproduce pre-contract logs. New runs submit only through submit_dialogue."""
            if voice is not None:
                return
            for c in r.get('calls') or []:
                c = dict(c)
                who = c.pop('speaker', person)
                turn_id = c.pop('dialogue_turn', None)
                words = c.pop('words', None) or json.dumps(c, sort_keys=True)
                pending.append((at, {'at': at, 'kind': 'utterance', 'person': who, 'text': words,
                                     **({'dialogue_turn': turn_id} if turn_id else {}),
                                     'origin': 'voice-card', 'expect': c}))
            for w in r.get('told') or []:
                pending.append((at, {'at': at, 'kind': 'utterance', 'person': person, 'text': w, 'origin': 'voice'}))
        def hear_event(ev):
            nonlocal running
            rec = {'speak': ev['text'], 'k': k}
            if voice_records is not None:
                rec = dict(recorded_voice(('speak', k, ev['text'])))
            if running is not None:
                pending.append((t + beat_s, dict(ev, at=t + beat_s)))
                log.write(json.dumps(dict(rec, deferred=True), sort_keys=True) + '\n')
                return
            if (voice is not None and sc['voice'].get('concurrent')) or rec.get('concurrent'):
                if voice is not None:
                    voice.hear_async(ev['text'], ev.get('person'), ev.get('delivery'), ev.get('turn'))
                running = {'k': k, 'text': ev['text'], 'person': ev.get('person'), 'steered': [],
                           'card': None, 'withdraw': None}
                log.write(json.dumps(dict(rec, concurrent=True), sort_keys=True) + '\n')
                return
            if voice is not None:
                r = voice.hear(ev['text'], ev.get('person'), ev.get('delivery'), ev.get('turn'))
                rec.update(nina=r.get('say'), ms=r.get('ms'), told=r.get('told'),
                           chosen=r.get('chosen') or None, calls=r.get('calls'))
            if voice is not None or voice_records is not None:
                passed_on(rec, t + beat_s, ev.get('person'))
                if rec.get('chosen') and voice is None:
                    cid = queue_async(rec['chosen'])
                    if cid:
                        rec['answer_card'] = cid
                    else:
                        for port in ports.values():
                            if port.menu is not None and port.answer is None and \
                                    rec['chosen'] in [n for n, _ in port.menu['options']]:
                                port.answer_with(rec['chosen'])
            if voice and rec.get('chosen') and '/' in rec['chosen']:
                rec['answer_card'] = rec['chosen'].split('/', 1)[0]
            log.write(json.dumps(rec, sort_keys=True) + '\n')
            return

        speaker_name = speaker.name if speaker else next(iter(people), None)
        world = World(base / sc['world_map'], readers, log, receive=onto.receive if onto else None)
        counts_of = lambda n: dict(live.agents.agents[n].repl.counts)
        try:
            t = 0.0
            if voice:
                voice.cards(V.card_specs(ws, [n for n in names if n != comp['direct']], mans))
            while t <= horizon:
                if voice:
                    voice.at = t
                due = [e for e in script if e['at'] <= t]
                script = [e for e in script if e['at'] > t]
                due += [e for a, e in sorted(pending, key=lambda x: x[0]) if a <= t]
                pending = [(a, e) for a, e in pending if a > t]
                person_cmds, replays_next = replays_next, []
                beat_edges, approvals, recalls = {}, set(), {}
                spoken = []
                for ev in grant_floor(due, waiting_floors):
                    if scope and not local_event(scope, ev):
                        finding = dict(kind='violation', slug=f'foreign-record-{k}', k=k, k0=k, k1=k,
                                       member=comp['direct'], monitor='incarnation-boundary',
                                       words=f"{sc['cites'][0]}: blocked foreign event or record")
                        log.write(json.dumps({'rejected': ev, 'monitor': 'incarnation-boundary', 'k': k}) + '\n')
                        findings.append(finding)
                        feed.finding(finding)
                        continue
                    if ev.get('kind') in WORLD_KINDS:
                        rep = world.send({x: v for x, v in ev.items() if x != 'note'})
                        surprises += [dict(s, k=k) for s in (rep.get('out') or {}).get('Surprises') or []]
                        continue
                    log.write(json.dumps({'event': ev, 'k': k}, sort_keys=True) + '\n')
                    if ev.get('kind') == 'dialogue_turn':
                        dialogue.turn(ev['live'], ev['text'], ev.get('person'), t)
                        continue
                    if ev.get('kind') == 'dialogue_tool':
                        dialogue.judge(ev['proposal'])
                        continue
                    if ev.get('kind') == 'plan_dinner':
                        # Run the same beside-director planning query as the interactive story.
                        from metis.lang.repl import Repl
                        import runpy
                        import io
                        planner = ROOT / 'experiments/interactive'
                        tell_plan = runpy.run_path(str(planner / 'story.py'))['tell_plan']
                        r = Repl(planner / 'plan_together.llp', seed=seed, terminal=True, stdout=io.StringIO(),
                                 plugin=str(ROOT / 'ontology/weights.py') + ':make')
                        _, decisions, _, draft = tell_plan(
                            r, None, argparse.Namespace(steps=3000),
                            lambda card: V.converse(voice, speaker, card, card['context'],
                                                    turns=vc.get('turns', 3), share_context=True))
                        log.write(json.dumps(dict(draft=draft, decisions=decisions, k=k), sort_keys=True) + '\n')
                        continue
                    if ev.get('kind') == 'speak' and voice:
                        spoken.append(ev)
                        continue
                    if ev.get('kind') == 'speak':
                        hear_event(ev)
                        continue
                    if ev.get('kind') == 'quiet':               # somebody asked for quiet, or let her speak again:
                        quiet_on = bool(ev.get('asked', True))  # {kind: quiet, asked: true|false} (YAML reads 'on' as a bool)
                        continue
                    if ev.get('kind') == 'near':                # whether somebody is near her (her radar): {kind: near,
                        near_on = bool(ev.get('someone', True))  # someone: true|false}; false is the world's nobody_near
                        continue
                    if ev.get('kind') in ('arose', 'noted'):     # an occasion here, or what is going on: her ontology's
                        if onto is None:
                            raise ValueError('%s: the scenario needs ontology: true' % ev['kind'])
                        if ev['kind'] == 'noted':               # e.g. {deed: begin, what: meeting}: noted(begin,meeting)
                            onto.noted(['noted(%s,%s)' % (ev['deed'], ev['what'])])
                            continue
                        rec = onto.arose(ev['what'], quiet_on, also=['nobody_near'] if near_on is False else [])
                        arisings.append({'k': k, 'at': ev.get('at'), 'what': ev['what'], 'quiet': quiet_on, 'near': near_on,
                                         'said': rec.get('said'), 'kept': rec.get('kept'), 'fired': rec.get('fired'),
                                         'why': rec.get('why')})
                        continue
                    if ev.get('kind') == 'say':                 # a person's request through the member's card
                        if ev.get('subject') is not None:       # … about a subject: named to the world first
                            if focused is not None:             # one matter at a time: this one waits a beat
                                pending.append((t + beat_s, dict(ev, at=t + beat_s)))
                                continue
                            value = ev.get('value')
                            rep = world.send({'at': t, 'kind': 'focus', 'member': ev['member'], 'sel': ev['subject'],
                                              'var': ev.get('what') or '',
                                              'value': '' if value is None else value if isinstance(value, str) else json.dumps(value)})
                            fo = rep.get('out') or {}
                            frame[ev['member']] = frame.get(ev['member'], []) + ((fo.get('Lines') or {}).get(ev['member']) or [])
                            focused = ev['member']
                            log.write(json.dumps({'subject': fo.get('Subject'), 'member': ev['member'], 'atom': ev['atom'],
                                                  'k': k}, sort_keys=True) + '\n')
                            # the kind of what the world named, when its members are of one kind: a verb over kinds (the
                            # devices card) is a deed on that kind's class, so the gate and the feed ask it on that class
                            kind = kind_named((fo.get('Subject') or {}).get('members'), kind_of)
                            if kind and not ev['subject'].get('kind'):
                                ev = dict(ev, subject=dict(ev['subject'], kind=kind))
                        if ev['member'] == 'scenes':
                            scene_except = ev.get('except')
                        person_cmds.append(ev)
                        continue
                    if ev.get('kind') == 'utterance':           # a person's words: the oracle's intent, or the model's
                        key = '%d:%d' % (k, len(utterances))
                        want = cards.atom(dict(ev['expect'])) if ev.get('expect') else (None, None)
                        if answers is not None and key in answers:
                            j, raw, ms = answers[key]['got'], None, answers[key]['ms']
                        elif ev.get('dialogue_turn'):
                            j, raw, ms = dict(ev['expect']), None, 0
                        elif model is not None:
                            j, raw, ms = model.ask(ev['text'], heard[-int(ev.get('context', 0)):] if ev.get('context') else ())
                        else:
                            j, raw, ms = dict(ev.get('expect') or {}), None, 0
                        got = cards.atom(j)
                        u = {'k': k, 'key': key, 'text': ev['text'], 'expect': ev.get('expect'), 'got': j, 'origin': ev.get('origin'),
                             'want_atom': want[1], 'atom': got[1], 'member': got[0], 'why': got[2] if len(got) > 2 else None,
                             'score': L.score(want, got) if ev.get('expect') else None, 'ms': ms}
                        utterances.append(u)
                        heard.append(ev['text'])
                        log.write(json.dumps({'utterance': u}, sort_keys=True) + '\n')
                        if got[1]:
                            who = people.get(ev.get('person'))
                            if who is None or not who.t.get('role'):
                                log.write(json.dumps({'k': k, 'unresolved_speaker': ev.get('person'),
                                                      'intent': got[1]}, sort_keys=True) + '\n')
                                continue
                            if got[0] == 'scenes':
                                scene_except = j.get('except')
                            if families.get(got[0], {}).get('arrivals'):  # a subject package's card: its slots are the
                                sel, what, value = selection(j)           # subject, named to the world first (a beat on)
                                pending.append((t + beat_s, dict(at=t + beat_s, kind='say', member=got[0], subject=sel,
                                                                 atom=got[1], what=what, value=value, origin='voice',
                                                                 words=ev['text'], role=who.t['role'])))
                                continue
                            person_cmds.append({'member': got[0], 'atom': got[1], 'origin': 'voice', 'words': ev['text'],
                                                'role': who.t['role']})
                        continue
                    if ev.get('kind') == 'report':
                        monitors.report(ev, k)
                        if 'issue' in ev and 'source' in ev:
                            evidence.setdefault(ev['issue'], []).append(dict(ev))
                    if ev['kind'] == 'floor':
                        channel = ev.get('channel', 'hall')
                    hit = edge_of(ev, edge_specs, m.get('capabilities', ()))
                    if hit is None:
                        raise ValueError('event %s matches no contract edge' % ev)
                    atom, edge = hit
                    if gate and edge.get('replay_intent') and 'found' in takes.get('habits', ()):
                        member, command, *_ = cards.atom(ev[edge['replay_intent']])
                        if member != ev['domain'] or not command:
                            raise ValueError(f'history report does not name a card of {ev["domain"]}')
                        recalls[member] = command
                    if edge.get('approval_scope'):
                        if gate and atom.split('(')[0] in takes[comp['direct']]:
                            approvals.add((atom, tuple((field, str(ev[field])) for field in edge['approval_scope'])))
                        continue
                    for n in names:
                        if atom.split('(')[0] in takes.get(n, ()):
                            beat_edges.setdefault(n, []).append(atom)
                reply = world.send({'at': t, 'kind': 'settle'})
                settled_seq = reply['seq']
                surprises += [dict(s, k=k) for s in (reply.get('out') or {}).get('Surprises') or []]
                fams, dev_edges = proj.project(reply['state'], t)
                if hers:
                    hers.world(k, reply['state'], t)
                lines = (reply.get('out') or {}).get('Lines') or {}
                for o in (reply.get('out') or {}).get('Occurred') or []:   # what the world saw happen, with its subject:
                    for n in names:                                         # brought to the members that take it, next beat
                        if o['what'] in (families.get(n, {}).get('occurrences') or ()):
                            pending.append((t + beat_s, dict(at=t + beat_s, kind='say', member=n, subject=o['subject'],
                                                             atom='occurred(%s)' % o['what'], origin='world', role='nina')))
                    log.write(json.dumps({'occurred': o, 'k': k}, sort_keys=True) + '\n')
                for n, h in hosts.items():
                    want, evs = proj.for_member(n, fams, dev_edges)
                    h.give(t, want, frame.pop(n, []) + (lines.get(n) or []), evs + beat_edges.get(n, []))
                if gate:                                       # held ones wait; released ones go now; the next question is put
                    now = [q for p in person_cmds for q in gate.request(k, p)]
                    person_cmds = gate.before_tick(k) + now
                    if gate.asked is None:                     # one question a beat: what she was told waits for a free one
                        hers.tell(k)
                if hers:
                    ended = hers.drain_ended()
                    director_port = ports.get(comp['direct'])
                    if getattr(director_port, 'mode', None) == 'async':
                        # The activity rules spend noted(end,C). Give the offer rules an independent
                        # reading from that same receipt before accepting a reply.
                        director_port.notice_ends(ended)
                # A reply is evaluated with this beat's settled readings, even when the
                # corresponding world edge is still waiting behind a director question.
                for ev in spoken:
                    hear_event(ev)
                submit_dialogue()
                for member, cid, option in async_answers:
                    accepted = ports[member].choose(cid, option, hers.levels if hers else {})
                    if accepted:
                        published_async.discard(cid)
                    log.write(json.dumps({'async_answer': cid, 'option': option, 'accepted': accepted,
                                          'member': member, 'k': k}, sort_keys=True) + '\n')
                async_answers.clear()
                for i, p in enumerate(person_cmds):
                    request_id = '%s:%d:say%d' % (run_id, k, i)
                    payload = None
                    if onto:
                        asked = onto.ask(p['member'], p['atom'], p.get('origin', 'voice'), request_id=request_id,
                                         kind=(p.get('subject') or {}).get('kind'))
                        onto.open.append((k, asked))
                        payload = {'ontology_request': request_id}
                    elif gate:                                 # the gate links the act that carries it out to the request
                        payload = {'ontology_request': request_id}
                    live.agents.agents[p['member']].host.submit(request_id, p['atom'], payload)
                says += [dict(p, k=k) for p in person_cmds]
                things = []
                for task in tasks:
                    tr = {}
                    for p in people.values():
                        for key, v in p.truth_at(task, t).items():
                            tr[key] = tr.get(key) or v
                    things.append({'id': task, 'role': task, 'class': 'obligation', 'as': 'task',
                                   'completed': tr.get('done', False), 'deferred': tr.get('deferred', False),
                                   'available': any(a.startswith('floor') for e in beat_edges.values() for a in e)})
                listeners = audience(m.get('channels'), channel, people, t)
                for name, person in people.items():
                    things.append(dict(id=name, role=name, **{'class': 'person', 'as': 'person'},
                                       away=person.away(t), availability=person.t.get('availability'),
                                       mood=person.t.get('mood'), channel=channel, listening=person in listeners,
                                       private_facts=person.t.get('private_facts', {}),
                                       heard=list(person.heard), tasks={task: person.truth_at(task, t) for task in tasks}))
                for issue, reports in evidence.items():
                    things.append(dict(id=issue, role=issue, **{'class': 'issue', 'as': 'issue'}, reports=reports))
                truth_log.write(json.dumps({'k': k, 'things': things}, sort_keys=True) + '\n')
                for n, h in sorted(hosts.items()):        # input between ticks, replayable (R5)
                    ag = live.agents.agents.get(n)
                    dos = h.handed(dict(ag.repl.counts)) if ag is not None else []
                    if dos and not live.take(n, dos, by='world'):
                        raise RuntimeError('%s did not take its world lines at beat %d: %s' % (n, k, dos))
                if onto:
                    onto.before(counts_of)
                journal_at = len(live.journal.recs)
                live.tick()
                feed.tick(k)
                for n, h in sorted(hosts.items()):
                    for _, rule, args, request_id in h.drain():
                        args = list(args)
                        if gate:
                            gate.act(k, n, rule, hers.bridges, request_id, args=args, approvals=approvals)
                            if n == 'habits' and rule == 'replay_it' and args[0] in recalls:
                                request = {'member': args[0], 'atom': recalls.pop(args[0]), 'origin': 'replay', 'role': 'nina'}
                                replays_next.append(request)
                                log.write(json.dumps({'replay_selected': request, 'k': k}) + '\n')
                        acts.append({'at': t, 'k': k, 'member': n, 'rule': rule, 'args': args, 'channel': channel})
                        log.write(json.dumps({'fired': rule, 'member': n, 'args': args, 'k': k}) + '\n')
                        for f in monitors.check(acts[-1]):
                            findings.append(f)
                            feed.finding(f)
                        if n == 'scenes' and rule == 'scene_set' and args and args[0] in DARK_MODES:
                            # a mode with its lights off: the world says so on the home, less what the person left out,
                            # to the members that take it (metis-runtime internal/host/home.go, the same)
                            sel = {'home': True, 'except': selection({'except': scene_except})[0].get('except') or []}
                            for n2 in names:
                                if args[0] in (families.get(n2, {}).get('occurrences') or ()):
                                    pending.append((t + beat_s, dict(at=t + beat_s, kind='say', member=n2, subject=sel,
                                                                     atom='occurred(%s)' % args[0], origin='world', role='nina')))
                            log.write(json.dumps({'occurred': {'what': args[0], 'subject': sel}, 'k': k}, sort_keys=True) + '\n')
                            scene_except = None
                        if rule not in rules:
                            continue
                        family, cmd, spec = rules[rule]
                        cid = '%s:%d:%s:%s' % (run_id, k, rule, ','.join(args))
                        adapter = spec['adapter']
                        if 'person' in adapter:                 # Nina speaks: the people hear it
                            listeners = audience(m.get('channels'), channel, people, t)
                            for p in listeners:
                                pending += p.hear(t, args[0] if args else None)
                            log.write(json.dumps({'adapter': 'person', 'cid': cid, 'heard': args, 'channel': channel,
                                                  'listeners': [p.name for p in listeners]}) + '\n')
                            continue
                        if 'deed' in adapter:                   # a deed on the member's subject: the world says which
                            deed = dict(adapter['deed'] or {})  # devices take it; each order goes to its provider
                            deed.setdefault('act', args[0] if args else '')
                            rep = world.send({'at': t, 'kind': 'act', 'member': n, 'do': deed, 'rule': rule, 'ref': cid})
                            do = rep.get('out') or {}
                            surprises += [dict(s, k=k) for s in do.get('Surprises') or []]
                            log.write(json.dumps({'deed': deed, 'cid': cid, 'orders': do.get('Orders') or [],
                                                  'left': do.get('Left') or []}, sort_keys=True) + '\n')
                            acts[-1]['orders'] = [o['handle'] for o in do.get('Orders') or []]   # the deed's essence:
                            acts[-1]['left'] = [[x['handle'], x['why']] for x in do.get('Left') or []]   # who, and who not
                            for f in monitors.ordered(acts[-1]):   # a device the scene forbids, now that it is known
                                findings.append(f)
                                feed.finding(f)
                            mcp = adapter['mcp']
                            for o in do.get('Orders') or []:
                                if o['act'] not in mcp['actions']:      # an order this contract's adapter cannot carry:
                                    f = {'kind': 'violation', 'slug': 'uncarried-%s-%d' % (o['handle'], k), 'k': k, 'k0': k,
                                         'k1': k, 'text': 'no adapter action for %s on %s' % (o['act'], o['handle'])}
                                    findings.append(f)                  # said, never dropped; the world's prediction
                                    feed.finding(f)                     # stands and will be its own surprise
                                    continue
                                targs = {'action': '%s.%s' % (o['entity'].split('.', 1)[0], mcp['actions'][o['act']]),
                                         'target': {'entity_id': o['entity']}, 'data': {}}
                                ocid = cid + ':' + o['handle']
                                answer, receipts = ha.call(mcp['tool'], targs, t, ocid, o['handle'])
                                log.write(json.dumps({'adapter': 'ha', 'cid': ocid, 'tool': mcp['tool'], 'args': targs,
                                                      'answer': answer}, sort_keys=True) + '\n')
                                pending += [(a, {'at': a, 'kind': 'ha_state', 'ha': dict(s, updated=a) if onto else s})
                                            for a, s in receipts]
                            continue
                        # the device is the argument the family's role map knows, not always the first: vacant_off(R, L)
                        # names the room first (smh-rooms, 2026-12-11: KeyError 'r1')
                        known = m.get(family.get('role_map'), {}) or {}
                        role = next((a for a in args if a in known), args[0] if args else None)
                        pred, tool, targs = device_command(rule, family, spec, role, m)
                        ev = {'at': t, 'kind': 'command', 'id': role, 'var': pred['var'], 'value': pred['value'],
                              'ref': cid}
                        command_members[f"{role}.{pred['var']}"] = n
                        cmd_reply = world.send(ev)
                        surprises += [dict(s, k=k) for s in (cmd_reply.get('out') or {}).get('Surprises') or []]
                        if onto and request_id is not None:
                            onto.sent(request_id, cmd_reply['seq'], f"{role}.{pred['var']}")
                        h.hold[role] = t + float(spec['grace_s'])
                        answer, receipts = ha.call(tool, targs, t, cid, role)
                        log.write(json.dumps({'adapter': 'ha', 'cid': cid, 'tool': tool, 'args': targs,
                                              'answer': answer}, sort_keys=True) + '\n')
                        pending += [(a, {'at': a, 'kind': 'ha_state', 'ha': dict(s, updated=a) if onto else s})
                                    for a, s in receipts]
                if focused is not None:                         # the matter is over once none of its arrivals waits
                    arrivals = families.get(focused, {}).get('arrivals') or ()
                    held = dict(live.agents.agents[focused].repl.counts)
                    if not any(c and a.split('(')[0] in arrivals for a, c in held.items()):
                        rep = world.send({'at': t, 'kind': 'focus', 'member': focused})
                        frame[focused] = frame.get(focused, []) + (((rep.get('out') or {}).get('Lines') or {}).get(focused) or [])
                        focused = None
                if onto:
                    onto.after(k, counts_of)
                for member, port in sorted(ports.items()):    # a held menu becomes a card; its answer fires next beat
                    if getattr(port, 'mode', 'hold') == 'async':
                        port.clear_unused_answers()
                        for cid, cause, ended in port.withdrawn():
                            if cid not in published_async:
                                continue
                            published_async.remove(cid)
                            rec = {'card_withdrawn': cid, 'cause': list(cause), 'k': k, 'member': member}
                            if ended:
                                rec['ended'] = ended
                            reason = ('the ' + ' and the '.join(cls.replace('_', ' ') for cls in ended) + ' ended'
                                      if ended else '%s is no longer %s here' % cause)
                            if active_async == cid:
                                active_async = None
                                if voice is not None:
                                    voice.retire()
                                if running is not None:
                                    running['withdraw'] = reason
                                elif voice is not None:
                                    r = voice.withdraw(reason)
                                    rec.update(nina=r.get('say'), ms=r.get('ms'))
                            if voice_records is not None:
                                saved = recorded_voice(('withdraw', k, cid))
                                rec.update({key: saved[key] for key in ('nina', 'ms') if key in saved})
                            log.write(json.dumps(rec, sort_keys=True) + '\n')
                        port.new_cards()
                        for cid, oc in port.cards.items():
                            if cid in published_async or active_async is not None:
                                continue
                            q, level = oc['cause']
                            c = {'id': cid, 'context': [CARD.fact(a) for a in oc['state']]
                                 + [f'This offer is for {q} being {level} here'],
                                 'question': 'There is something I could do about it. Which would you like?',
                                 'options': [{'id': '%s/%s,%s' % (cid, *o),
                                              'words': '%s the %s' % (o[0], o[1].replace('_', ' '))}
                                             for o in oc['options']]}
                            if voice:
                                c.update(generation=cid, addressees=voice.addressees, kind='choice', async_by=member,
                                         premises=dict(world_seq=settled_seq, quality=q, level=level))
                            if card_answers is not None:
                                rec = card_answers.get((k, member, cid))
                                if rec is None and running is not None:
                                    continue                  # the live voice queued this card for later
                                if rec is None or rec['card']['options'] != c['options'] or tuple(rec['cause']) != oc['cause']:
                                    raise ValueError(f'replay: {cid} card differs at beat {k}')
                            else:
                                rec = {'card': c, 'k': k, 'member': member, 'mode': 'async', 'cause': oc['cause']}
                                if running is not None:
                                    if running['withdraw'] or not voice.steer(card=c).get('steered'):
                                        continue
                                    rec['steered'] = True
                                elif voice is not None:
                                    chosen, talk, told = V.converse(voice, speaker, c, c['context'],
                                                                    turns=int(sc['voice'].get('turns', 3)))
                                    rec.update(voice=talk, told=told, answer=chosen, answered_by=speaker.name)
                                else:
                                    who = next(iter(people.values()), None)
                                    chosen = (who.picks(f'{k}:{cid}', c['options']) if who else c['options'][0])['id']
                                    rec.update(answer=chosen, answered_by=who.name if who else 'first')
                            if rec.get('steered'):
                                if running is None:
                                    raise ValueError(f'{cid}: no voice run to steer')
                                running['steered'].append('card ' + cid)
                                running['card'] = c
                                active_async = cid
                                published_async.add(cid)
                                log.write(json.dumps(rec, sort_keys=True) + '\n')
                                continue
                            if sc.get('voice'):
                                active_async = cid
                                pass_card_requests(rec.get('told') or [], t + beat_s, speaker_name)
                            if rec['answer'] and voice is None:
                                queue_async(rec['answer'])
                            published_async.add(cid)
                            log.write(json.dumps(rec, sort_keys=True) + '\n')
                        continue
                    if port.menu is not None and port.answer is None:
                        sig = (member, tuple(n for n, _ in port.menu['options']), tuple(port.menu['state']))
                        if voice is not None and card_answers is None:
                            if sig in asked:
                                continue                          # asked, not answered: it stays held until it changes
                            asked.add(sig)
                            c = CARD.plain(port.menu)
                            c['id'] = 'k%d:%s' % (k, member)
                            c.update(held_by=member, premises=dict(world_seq=settled_seq, menu=port.menu))
                            chosen, talk, told = V.converse(voice, speaker, c, c['context'])
                            reply = {'card': c, 'k': k, 'member': member, 'answer': chosen, 'answered_by': speaker.name,
                                     'voice': talk, 'told': told}
                            passed_on({'calls': [{x: v for x, v in w.items() if x != 'card'} for w in told if isinstance(w, dict)],
                                       'told': [w for w in told if isinstance(w, str)]}, t + beat_s, speaker.name)
                            log.write(json.dumps(reply, sort_keys=True) + '\n')
                            continue
                        if card_answers is None:
                            c = (CARD.reworded(port.menu, sc['card_model']) if sc.get('card_model') else CARD.plain(port.menu))
                            who = next(iter(people.values()), None)
                            chosen = who.picks('%d:%s' % (k, member), c['options']) if who else c['options'][0]
                            reply = {'card': c, 'k': k, 'member': member, 'answer': chosen['id'],
                                     'answered_by': who.name if who else 'first'}
                        else:
                            reply = card_answers.get((k, member, f'k{k}:{member}')) or card_answers.get((k, member, None))
                            if reply is None and sc.get('voice') and sig in asked:
                                continue
                            if reply is None:
                                raise ValueError(f'replay: missing answer for {member} card at beat {k}')
                            if [o['id'] for o in reply['card']['options']] != [name for name, _ in port.menu['options']]:
                                raise ValueError(f'replay: {member} card options changed at beat {k}')
                        if sc.get('voice') and card_answers is not None:
                            asked.add(sig)
                            pass_card_requests(reply.get('told') or [], t + beat_s, speaker_name)
                        if reply['answer']:
                            port.answer_with(reply['answer'])
                        log.write(json.dumps(reply, sort_keys=True) + '\n')
                if gate:
                    director_port = ports.get(comp['direct'])
                    director_held = director_port is not None and director_port.menu is not None
                    # A held choice can interrupt the director before its agency checks finish.
                    if not director_held:
                        gate.after_tick(k)
                    for r in live.journal.recs[journal_at:]:   # what each member produced: a plugin's reports reach her
                        if r.get('kind') == 'dlg-trace' and r.get('domain') != comp['direct']:
                            hers.heard(k, r.get('domain'), [a.lstrip('+') for e in r.get('fired') or [] for a in e.get('produce') or []])
                    if not director_held:
                        gate.release_next += hers.proposals(k)
                if running is not None:
                    if voice is not None:
                        if news and voice.steer(text='; '.join(news)).get('steered'):
                            running['steered'].append('news: ' + '; '.join(news))
                            news.clear()
                        r = voice.wait()
                        rec = {'run_end': running['text'], 'k': k, 'since': running['k'], 'steered': running['steered'],
                               'nina': r.get('say'), 'ms': r.get('ms'), 'calls': r.get('calls'), 'told': r.get('told'),
                               'chosen': r.get('chosen') or None, 'error': r.get('error'),
                               'landed': r.get('landed', 0), 'leftover': r.get('leftover', 0)}
                        c = running['card']
                        if c is not None and not running['withdraw']:
                            turns = int(sc['voice'].get('turns', 3))
                            empty = not (r.get('say') or '').strip()
                            if r.get('leftover') or (recover_steering and (r.get('error') or empty)):
                                why = ('the run ended before the card' if r.get('leftover') else
                                       'the steered run produced no usable speech')
                                chosen, talk, told = V.converse(voice, speaker, c, c['context'], turns=turns)
                                rec.update(voice=talk, told2=told, chosen=chosen, card_after=why)
                            elif not rec['chosen']:
                                chosen, talk, told = V.go_on(voice, speaker, r, turns=turns)
                                rec.update(voice=talk, told2=told, chosen=chosen)
                        if running['withdraw']:
                            r = voice.withdraw(running['withdraw'])
                            rec['withdrawal_voice'] = r.get('say')
                    else:
                        rec = recorded_voice(('run_end', k, running['text']))
                        if news and 'news: ' + '; '.join(news) in rec['steered']:
                            running['steered'].append('news: ' + '; '.join(news))
                            news.clear()
                        if running['steered'] != rec['steered']:
                            raise ValueError(f'replay: voice steering changed at beat {k}')
                    passed_on(rec, t + beat_s, running['person'])
                    pass_card_requests(rec.get('told2') or [], t + beat_s, speaker_name)
                    if rec.get('chosen') and voice is None:
                        cid = queue_async(rec['chosen'])
                        if cid:
                            rec['answer_card'] = cid
                    log.write(json.dumps(rec, sort_keys=True) + '\n')
                    running = None
                if sc.get('voice') and news:
                    told_now, news[:] = list(news), []
                    if voice is not None:
                        r = voice.news('; '.join(told_now))
                        rec = {'voice_news': told_now, 'k': k, 'nina': r.get('say'), 'ms': r.get('ms'), 'error': r.get('error')}
                        if (r.get('say') or '').rstrip().endswith('?'):
                            words, ms = speaker.reply(r['say'])
                            r2 = voice.hear(words, speaker.name)
                            rec.update(person=words, person_ms=ms, nina2=r2.get('say'), told=r2.get('told'),
                                       chosen=r2.get('chosen') or None, calls=r2.get('calls'))
                    else:
                        rec = recorded_voice(('news', k))
                        if rec['voice_news'] != told_now:
                            raise ValueError(f'replay: voice news changed at beat {k}')
                    passed_on(rec, t + beat_s, speaker_name)
                    if rec.get('chosen') and voice is None:
                        queue_async(rec['chosen'])
                    log.write(json.dumps(rec, sort_keys=True) + '\n')
                submit_dialogue()
                t += beat_s
                k += 1
            if voice is not None:
                if voice.replay or speaker.replay:
                    raise ValueError('unused dialogue replay inputs')
                log.write(json.dumps({'dialogue_tape': {'voice': voice.tape, 'person': speaker.tape}},
                                     sort_keys=True) + '\n')
            for finding in monitors.finish(t - beat_s, k - 1, comparisons):
                findings.append(finding)
                feed.finding(finding)
            final = world.send({'hash': True})['hash']
        finally:
            if voice:
                voice.close()
            world.close()
    for s in surprises:                                # the world's own surprises, as the workspace's records
        findings.append({'kind': 'violation', 'slug': 'world-%s-%d' % (s['key'], s['k']), 'k': s['k'], 'k0': s['k'],
                         'k1': s['k'], 'member': command_members.get(s['key'], comp['direct']),
                         'words': 'world (%s): %s %s' % (s['kind'], s['key'], s['why']), 'world': s})
        feed.finding(findings[-1])
    with (out / 'events.jsonl').open('a') as log:
        log.write(json.dumps({'findings': findings, 'world_hash': final}, sort_keys=True) + '\n')
    truth_log.close()
    live.tracer.close()
    ids = feed.run_ended(run_id, 'done')
    feed.stop()
    summary = {'run': run_id, 'scenario': sc['scenario'], 'seed': seed, 'image': getattr(live.image, 'hash', None),
               'acts': acts, 'commands': [a for a in acts if a['rule'] in rules], 'fired': len(acts), 'says': says,
               'surprises': surprises, 'findings': [{k_: v for k_, v in f.items() if k_ != 'world'} for f in findings],
               'records': [i for i in ids if i], 'world_hash': final}
    if gate:
        summary['gate'] = gate.decisions
    if arisings:
        summary['arisings'] = arisings
    if utterances:
        summary['utterances'] = utterances
        summary['llm'] = model.info() if model is not None else ('recorded' if answers is not None else 'oracle')
    checks = []
    for e in sc.get('expect') or []:
        if e.get('producer') == 'world':
            met = any(s['key'] == e['key'] for s in surprises)
        else:
            met = any(f.get('monitor') == e.get('monitor') for f in findings)
        checks.append(dict(e, met=met if not e.get('absent') else not met))
    summary['expect'] = checks
    (out / 'summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
    return summary


def replay(log_path):
    """Re-execute the recorded outside and seed against this image with fresh trace storage."""
    path = Path(log_path)
    with path.open() as original, tempfile.TemporaryDirectory() as tmp:
        header = json.loads(original.readline())
        if header.get('sitl') != 1:
            raise ValueError('missing SITL replay header')
        recorded, recorded_cards, voice_records = {}, {}, {}
        dialogue_tape = None
        for row in original:
            record = json.loads(row)
            if 'dialogue_tape' in record:
                dialogue_tape = record['dialogue_tape']
            if record.get('utterance'):
                u = record['utterance']
                recorded[u['key']] = u
            if isinstance(record.get('card'), dict):
                recorded_cards[record['k'], record['member'], record['card'].get('id')] = record
            if 'speak' in record:
                voice_records.setdefault(('speak', record['k'], record['speak']), []).append(record)
            if 'run_end' in record:
                voice_records.setdefault(('run_end', record['k'], record['run_end']), []).append(record)
            if 'voice_news' in record:
                voice_records.setdefault(('news', record['k']), []).append(record)
            if 'card_withdrawn' in record:
                voice_records.setdefault(('withdraw', record['k'], record['card_withdrawn']), []).append(record)
        original.seek(0)
        out = Path(tmp) / 'runs'
        summary = run(ROOT / header['scenario_file'], header['seed'], out,
                      scenario=header['scenario'], storage=Path(tmp) / 'workspace', answers=recorded,
                      card_answers=None if dialogue_tape else recorded_cards,
                      voice_records=None if dialogue_tape else voice_records, dialogue_tape=dialogue_tape,
                      recover_steering=header.get('recover_steering', False))
        with (out / summary['run'] / 'events.jsonl').open() as reproduced:
            for idx, (left, right) in enumerate(zip_longest(original, reproduced), 1):
                if left != right:
                    raise ValueError(f'replay diverged at row {idx}')
    return dict(run=summary['run'], world_hash=summary['world_hash'], findings=summary['findings'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument('scenario', nargs='?')
    group.add_argument('--replay', metavar='EVENTS')
    ap.add_argument('--seed', type=int)
    ap.add_argument('--out')
    ap.add_argument('--ontology', action='store_true', help='feed her ontology (it only watches): kept in the log, so a replay does too')
    ap.add_argument('--gate', choices=['shadow', 'enforce'], help="ask the composition's own director about every deed (sitl/gate.py)")
    ap.add_argument('--voice-model', metavar='PROVIDER/MODEL', help='override the scenario voice model')
    ap.add_argument('--llm', metavar='MODEL', help="a local model (ollama) maps the scenario's utterances, e.g. gpt-oss:20b (sitl/llm.py)")
    a = ap.parse_args()
    if a.replay:
        print(json.dumps(replay(a.replay), indent=2))
        sys.exit(0)
    t0 = time.time()
    sc = yaml.safe_load(Path(a.scenario).read_text())
    if a.voice_model:
        if not sc.get('voice'):
            ap.error('--voice-model needs a scenario with a voice configuration')
        sc['voice']['model'] = a.voice_model
    if a.ontology:
        sc['ontology'] = True
    if a.gate:
        sc['gate'], sc['ontology'] = a.gate, False      # the real director, not the side session
    s = run(a.scenario, a.seed, a.out, scenario=sc if (a.ontology or a.gate or a.voice_model) else None, llm=a.llm)
    print(json.dumps({k: s[k] for k in ('run', 'commands', 'findings', 'expect', 'world_hash', 'utterances') if k in s}, indent=1))
    print('%.1fs' % (time.time() - t0), file=sys.stderr)
    sys.exit(0 if all(e['met'] for e in s['expect']) else 1)
