"""The ontology's feed (ontology_feed.py, RUNTIME step 1): the mapping, one question a beat, the three kinds of answer."""
import re
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ontology_feed as of  # noqa: E402
from gate import Gate  # noqa: E402

ROOT = of.ROOT
DEVICES = ROOT / 'devices'
PROGRAM = DEVICES / 'director/director.llp'
pytest.importorskip('metis')


@pytest.fixture
def feed():
    log = []
    f = of.Feed(PROGRAM, DEVICES, log.append)
    f.seen = log
    return f


def atoms():
    """(member, the atom asked, its verb's deed and class, or reads) of every verb of every package: a row with no
    slot is asked as itself (devices: cmd(turn_on)), the others with x in each slot (its constants kept)."""
    sk = of.ports.skills(DEVICES)
    for d, verbs in sk.items():
        if isinstance(verbs, dict):
            for row in of.words(DEVICES / d / 'intent.yaml')['map']:
                a = row['atom'].replace(' ', '')
                yield d, re.sub(r'\{[^{}]*\}', 'x', a), verbs[row['verb']]


def test_every_command_atom_is_one_deed_or_a_question():
    s, seen = of.Skills(DEVICES), 0
    for d, pred, entry in atoms():
        got = s.of(d, pred)
        want = tuple(entry) if isinstance(entry, list) else entry
        if isinstance(want, tuple) and want[1] is None and s.notions.get(d):
            want = of.UNKINDED  # a verb over kinds asked with no kind: its class is the device's kind's
        assert got == want, (d, pred)
        seen += 1
    assert seen >= 41


def test_on_and_off_are_verbs_not_booleans(feed, tmp_path):
    """YAML reads a plain ON as true: every ON and OFF was unmapped when the files were read that way. The devices
    card is over kinds (s-bc9a6dee): its ON and OFF are asked on a light, its subject's kind, as a person's "the
    lights" names it (the lights card it replaced was lighting's only)."""
    for d, on, off, cls, kind in (('devices', 'cmd(turn_on)', 'cmd(turn_off)', 'lighting', 'light'),
                                  ('air', 'cmd_air(on,x)', 'cmd_air(off,x)', 'airing', None)):
        assert feed.skills.of(d, on, kind) == ('begin', cls) and feed.skills.of(d, off, kind) == ('end', cls)
    # CONTROL: read as YAML reads it, a plain ON is no verb; ports.words keeps it one
    (tmp_path / 'v.yaml').write_text('verb: ON\n')
    assert yaml.safe_load((tmp_path / 'v.yaml').read_text())['verb'] is True
    assert of.words(tmp_path / 'v.yaml')['verb'] == 'ON'


def test_one_predicate_is_as_many_deeds_as_its_rows_constants(feed):
    """An atom is the row whose template it fills, constants included: one predicate for a card's verbs maps each to
    its own deed, on two unrelated verbs (a recuperator's speed; its heater, a heating switch). CONTROL: rows of one
    predicate that no constant tells apart are two deeds for one atom, never guessed."""
    feed.skills.rows[('air', 'cmd_air')] = [(['night', None], 'NIGHT', ('set', 'airing')),
                                           (['heat_on', None], 'HEAT_ON', ('begin', 'heating')),
                                           (['off', None], 'OFF', ('end', 'airing'))]
    assert feed.skills.of('air', 'cmd_air(night,u1)') == ('set', 'airing')
    assert feed.skills.of('air', 'cmd_air(heat_on, u2)') == ('begin', 'heating')
    assert feed.skills.of('air', 'cmd_air(off,u1)') == ('end', 'airing')
    assert feed.skills.of('air', 'cmd_air(boost,u1)') is None                     # a constant no row has
    assert feed.skills.of('air', 'cmd_air(night)') is None                        # another arity
    feed.skills.rows[('air', 'cmd_air')].append(([None, None], 'ANY', ('begin', 'airing')))
    with pytest.raises(of.Ambiguous):                                  # CONTROL: nothing tells them apart
        feed.skills.of('air', 'cmd_air(night,u1)')


def test_what_is_two_deeds_is_never_guessed(feed):
    feed.skills.rows[('air', 'cmd_both')] = [([None], 'A', ('begin', 'airing')), ([None], 'B', ('end', 'airing'))]
    r = feed.ask('air', 'cmd_both(x)', 'voice')
    assert r['decision'] == 'unmapped' and 'deed' not in r


def test_an_unknown_atom_and_package_are_unmapped_and_questions_are_not_asked(feed):
    assert feed.ask('devices', 'cmd_explode(x)', 'voice')['decision'] == 'unmapped'
    assert feed.ask('nobody', 'cmd(turn_on)', 'voice')['decision'] == 'unmapped'
    assert feed.ask('comfort', 'cmd_comfort(bedroom)', 'voice')['decision'] == 'reads'   # its own reading; it also sets a goal now
    assert feed.ask('habits', 'anything', 'voice')['decision'] == 'replays'


def test_a_switch_is_turned_on_by_its_kind(feed):
    """"the switches on": the card's kind slot names switch, and its port's notion says what a switch is (a function
    of hers: what it drives is no class, ha.llp ha_switch), so ON and OFF on a switch are her deeds and go. CONTROL:
    a switch is not set nor opened (no verb of the card does that on a function), declined, never guessed."""
    assert feed.skills.of('devices', 'cmd(turn_on)', 'switch') == ('begin', 'function')
    assert feed.skills.of('devices', 'cmd(turn_off)', 'switch') == ('end', 'function')
    assert feed.ask('devices', 'cmd(turn_on)', 'voice', kind='switch')['decision'] == 'go'
    assert feed.skills.of('devices', 'cmd(set)', 'switch') is None
    assert feed.ask('devices', 'cmd(open)', 'voice', kind='switch')['decision'] == 'unmapped'


def asked(skills):
    """(member, atom, kind) of every verb that is a deed: a card over kinds (a verb of it has no one class: the
    devices card) asked on each kind of device each verb reaches, in the card's words (light, door); the others
    without a kind, a slot as x (atoms())."""
    for d, verbs in of.ports.skills(DEVICES).items():
        if not isinstance(verbs, dict):
            continue
        over = any(isinstance(w, list) and w[1] is None for w in verbs.values())
        for row in of.words(DEVICES / d / 'intent.yaml')['map']:
            a = re.sub(r'\{[^{}]*\}', 'x', row['atom'].replace(' ', ''))
            if not isinstance(verbs[row['verb']], list):
                continue
            if not over:
                yield d, a, None
                continue
            for n, c in sorted(skills.notions[d].items()):
                if any(k[1] == c for k in skills.kinds[(d, row['verb'])]):
                    yield d, a, n


def test_every_skill_gets_an_answer(feed):
    """Mild deeds go. An explicit owner request supplies consent for Agenda REMOVE, forgetting a routine, opening a
    door or a valve, and silencing a siren or disarming an alarm. A verb over kinds is asked on each kind it reaches
    (ON on a light is begin lighting): asked with no kind it is a deed on no class, and nothing answers it."""
    got = {(d, a, n): feed.ask(d, a, 'voice', kind=n)['decision'] for d, a, n in asked(feed.skills)}
    assert len([k for k in got if k[2]]) >= 50                                  # the devices card's verbs, by kind
    assert {k: v for k, v in got.items() if v not in ('go', 'held_nothing_against')} == {}
    held = sorted((k for k, v in got.items() if v == 'held_nothing_against'), key=str)   # a door lets people in
    assert held == [('agenda', 'cmd_agenda(remove,my_tasks)', None), ('agenda', 'cmd_agenda(remove,x)', None),
                    ('devices', 'cmd(disarm)', 'alarm'), ('devices', 'cmd(open)', 'door'),
                    ('devices', 'cmd(open)', 'valve'), ('devices', 'cmd(silence)', 'siren'),
                    ('routines', 'cmd_routine(retire)', None), ('told', 'cmd_told(forget,x)', None)]
    # CONTROL: a kind the verb does not reach, or no word of the card's, is declined, never guessed
    assert feed.ask('devices', 'cmd(turn_on)', 'voice', kind='window')['decision'] == 'unmapped'
    assert feed.ask('devices', 'cmd(turn_on)', 'voice', kind='lamp')['decision'] == 'unmapped'


def test_a_scenarios_say_is_a_command_of_its_card():
    """Every person's command a scenario over the home's devices scripts is a row of its card's intent map (a lift
    renames its atoms: b01-c02's cmd_air_on(u1) stayed when air's became cmd_air(on, u1), and nothing took it)."""
    s, seen = of.Skills(DEVICES), 0
    for f in sorted((ROOT / 'workspaces').glob('*/scenarios/**/*.yaml')):
        sc = yaml.safe_load(f.read_text())
        if not isinstance(sc, dict) or (f.parent / str(sc.get('workspace'))).resolve() != DEVICES.resolve():
            continue
        for ev in sc.get('script') or []:
            if isinstance(ev, dict) and ev.get('kind') == 'say' and ev.get('atom'):
                assert s.of(ev['member'], ev['atom']) is not None, (f.name, ev['atom'])
                seen += 1
    assert seen >= 2
    assert s.of('air', 'cmd_air_on(u1)') is None                       # CONTROL: the atom before the air lift


def test_the_origin_is_kept_and_the_rules_never_see_it(feed):
    """Open permissions: one role for all, and who it really was beside it."""
    rs = [feed.ask('air', 'cmd_air(on,u1)', o) for o in ('voice', 'task', 'message', 'nina', 'somebody')]
    assert [r['origin'] for r in rs] == ['voice', 'task', 'message', 'nina', 'unknown']
    assert {r['asked_as'] for r in rs} == {'owner'} and {r['decision'] for r in rs} == {'go'}


def test_nothing_of_one_question_meets_the_next(feed):
    d = feed.director
    d.beat(['asked(remove,food)'])                     # nobody's: no answer
    _, after = d.beat(['asker(owner)'])                # the next question's role
    assert not [a for a in after if a.split('(')[0] in ('held', 'weigh', 'go', 'asked')]
    d.beat(['noted(end,music)'])                       # an end of nothing
    _, after = d.beat(['noted(begin,music)'])
    assert after['going(music)'] == 1 and not after['over(music)']
    d.beat(['weigh(begin,washing)'])                   # weighed: nothing against it
    _, after = d.beat(['at(rest,here)'])
    assert not [a for a in after if a.startswith('doubt')]


def test_local_completion_is_remembered(feed):
    r = feed.ask('timers', 'cmd_timer', 'voice')
    assert r['decision'] == 'go' and not feed.director.memory
    assert feed.done(r)['memory'] == {'going(timer)': 1}
    assert feed.done(feed.ask('timers', 'cmd_timers_off', 'voice'))['memory'] == {}


def test_a_failure_is_not_a_no_and_changes_nothing(feed, monkeypatch):
    feed.done(feed.ask('timers', 'cmd_timer', 'voice'))
    before = dict(feed.director.memory)
    def failed(*args, **kwargs):
        raise RuntimeError('sampler unavailable')

    monkeypatch.setattr(of, 'sample', failed)
    r = feed.ask('timers', 'cmd_timers_off', 'voice')
    assert r['decision'] == 'director_failed' and dict(feed.director.memory) == before
    monkeypatch.undo()
    assert feed.ask('timers', 'cmd_timers_off', 'voice')['decision'] == 'go'


def test_no_answer_is_its_own_decision(feed):
    feed.skills.rows[('music', 'cmd_odd')] = [([], 'X', ('begin', 'bathing'))]      # applies, and is not marked
    feed.skills.rows[('music', 'cmd_silly')] = [([], 'X', ('pause', 'rain'))]       # makes no sense
    assert feed.ask('music', 'cmd_odd', 'voice')['decision'] == 'no_answer'
    assert feed.ask('music', 'cmd_silly', 'voice')['decision'] == 'no_answer'
    assert feed.seen[-1]['kind'] == 'ask'


# ── whose outcome is it ──

def ends(feed, requests, before, after, k=1):
    feed.open = [(0, feed.ask(m, a, 'voice')) for m, a in requests]
    n = len(feed.seen)
    feed.before(lambda m: before)
    feed.after(k, lambda m: after)
    return [(r['kind'], r.get('outcome')) for r in feed.seen[n:]]


def test_a_device_outcome_reports_sent_or_refused(feed):
    air = ('air', 'cmd_air(on,u1)')
    assert ends(feed, [air], {}, {'done(on)': 1}) == [('ended', 'sent')]
    assert not feed.director.memory and not feed.open
    assert ends(feed, [air], {}, {'refused(on)': 1}) == [('ended', 'refused')]
    assert not feed.director.memory


def test_an_old_outcome_is_not_this_requests(feed):
    assert ends(feed, [('air', 'cmd_air(on,u1)')], {'done(on)': 1}, {'done(on)': 1}) == []
    assert len(feed.open) == 1 and not feed.director.memory
    feed.before(lambda m: {'done(on)': 1})
    feed.after(feed.WAIT, lambda m: {'done(on)': 1})
    assert feed.seen[-1]['outcome'] == 'none' and not feed.open and not feed.director.memory


def test_two_requests_are_never_mixed_up(feed):
    two = [('air', 'cmd_air(on,u1)'), ('air', 'cmd_air(on,u2)')]
    assert ends(feed, two, {}, {'done(on)': 2}) == [('ended', 'sent')] * 2
    feed.director.memory.clear()
    assert ends(feed, two, {}, {'done(on)': 1, 'refused(on)': 1}) == [('ended', 'unmatched')]
    assert ends(feed, two, {}, {'done(on)': 1}) == [('ended', 'unmatched')]
    assert not feed.director.memory and not feed.open


def test_each_package_says_it_in_its_own_words(feed):
    said = feed.skills.ends
    assert said['music'] == {'ok': 'done', 'no': 'refused'} and said['air']['done'] == 'done'
    assert ends(feed, [('music', 'cmd_take(g1)')], {}, {'ok(music)': 1}) == [('ended', 'sent')]


def test_only_the_world_receipt_for_the_request_notes_it_once(feed):
    bedroom = feed.ask('air', 'cmd_air(on,u1)', 'voice', request_id='bedroom')
    living_room = feed.ask('air', 'cmd_air(on,u2)', 'voice', request_id='living-room')
    feed.open = [(0, bedroom), (0, living_room)]
    feed.sent('bedroom', 5, 'u1.power')
    feed.sent('living-room', 6, 'u2.power')

    feed.receive({'Seq': 9, 'Key': 'u1.power', 'End': 'confirmed'})
    feed.receive({'Seq': 6, 'Key': 'u2.power', 'End': 'expired'})
    assert not feed.director.memory
    receipt = {'Seq': 5, 'Key': 'u1.power', 'End': 'confirmed'}
    feed.receive(receipt)
    feed.receive(receipt)
    feed.receive({'Seq': 6, 'Key': 'u2.power', 'End': 'confirmed'})
    noted = [row for row in feed.seen if row['kind'] == 'noted']
    assert [row['request'] for row in noted] == ['bedroom']
    assert feed.director.memory == {'going(airing)': 1}


def test_a_device_that_did_not_obey_is_not_remembered_as_running(tmp_path):
    """The bedroom unit confirms the command. The living-room unit ignores it and expires."""
    import json
    import subprocess
    sc = ROOT / 'workspaces/home/scenarios/devices/b01-c02-ventilation.yaml'
    r = subprocess.run([str(ROOT / 'sitl/run.sh'), str(sc), '--ontology', '--out', str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]
    run = json.loads(r.stdout)['run']
    rows = [json.loads(line) for line in (tmp_path / run / 'events.jsonl').read_text().splitlines()]
    noted = [(x['k'], x['ontology']) for x in rows if x.get('ontology', {}).get('kind') == 'noted']
    assert [rec['atom'] for _, rec in noted] == ['cmd_air(on,u1)']
    k, rec = noted[0]
    assert rec['receipt']['Key'] == 'u1.power'
    assert rec['receipt']['End'] == 'confirmed'
    assert rec['memory'] == {'going(airing)': 1}
    assert any(x['k'] < k and x['ontology'].get('outcome') == 'sent' for x in rows if 'ontology' in x)
    assert any(x['ontology'].get('atom') == 'cmd_air(on,u2)' and x['ontology'].get('outcome') == 'expired'
               for x in rows if 'ontology' in x)


@pytest.mark.parametrize(
    ("mode", "role", "origin", "goes_now"),
    [
        ("shadow", "service", "task", True),
        ("enforce", "service", "task", False),
        ("enforce", "owner", "task", False),
        ("enforce", "guest", "voice", True),
    ],
)
def test_mild_task_dispatch_respects_enforce_permissions(mode, role, origin, goes_now):
    gate = Gate(None, 'director', of.Skills(DEVICES), ROOT, mode, lambda _: None, {})
    request = {'member': 'escalate', 'atom': 'cmd_escalate(escalate)', 'role': role, 'origin': origin}
    assert bool(gate.request(0, request)) is goes_now
    assert len(gate.queue) == 1


def test_a_verb_over_kinds_with_no_kind_is_declined(feed):
    """A say from an utterance names a device, not its kind (metis-releaser, the release gate: reading-a and reading-b
    asked the director asked(begin, None), refused as no_answer). With no kind, a verb over kinds (ON on the devices
    card) has no class: unkinded, never asked on no class. CONTROLS: with the device's kind it is begin lighting; a
    verb of that card with a class of its own (SOUND: begin alarming) needs no kind."""
    assert feed.skills.of('devices', 'cmd(turn_on)') == of.UNKINDED
    assert feed.ask('devices', 'cmd(turn_on)', 'voice')['decision'] == of.UNKINDED
    assert feed.skills.of('devices', 'cmd(turn_on)', 'light') == ('begin', 'lighting')
    assert feed.skills.of('devices', 'cmd(sound)') == ('begin', 'alarming')


def test_the_kind_is_the_named_devices():
    """The kind a request carries is the world's: the discovered kind of the devices it named, when one; several
    kinds, or a device of no known kind, give none (and the card's verb is declined)."""
    import loop
    kind_of = {'bay_lamp': 'light', 'cove_lamp': 'light', 'hall_door': 'door'}
    assert loop.kind_named(['bay_lamp'], kind_of) == 'light'
    assert loop.kind_named(['bay_lamp', 'cove_lamp'], kind_of) == 'light'
    assert loop.kind_named(['bay_lamp', 'hall_door'], kind_of) is None
    assert loop.kind_named(['bay_lamp', 'unknown'], kind_of) is None
    assert loop.kind_named([], kind_of) is None



@pytest.mark.parametrize(("mode", "goes"), [("enforce", False), ("shadow", True)])
def test_a_verb_over_kinds_on_a_device_of_no_kind_is_refused(mode, goes):
    """ON on the devices card with no kind (the device named is of no known kind) is refused by the gate, as nina-live
    refuses an undeclared kind (core/kinds.go), never let go ungated nor asked on no class; shadow lets it go and says
    so. CONTROL: the same request with the device's kind is asked of her rules (queued), not refused."""
    gate = Gate(None, 'director', of.Skills(DEVICES), ROOT, mode, lambda _: None, {})
    request = {'member': 'devices', 'atom': 'cmd(turn_on)', 'role': 'owner', 'origin': 'voice', 'subject': {}}
    assert bool(gate.request(0, request)) is goes
    assert gate.decisions[-1]['decision'] == of.UNKINDED and not gate.queue
    kinded = dict(request, subject={'kind': 'light'})
    gate.request(1, kinded)
    assert len(gate.queue) == 1 and gate.queue[0]['cls'] == 'lighting'
