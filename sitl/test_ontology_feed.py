"""The ontology's feed (ontology_feed.py, RUNTIME step 1): the mapping, one question a beat, the three kinds of answer."""
import sys
from pathlib import Path

import pytest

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
    slot is asked as itself (devices: cmd(turn_on)), the others as their predicate on x."""
    sk = of.bridges.skills(DEVICES)
    for d, verbs in sk.items():
        if isinstance(verbs, dict):
            for row in of.words(DEVICES / d / 'intent.yaml')['map']:
                a = row['atom'].replace(' ', '')
                yield d, (a if '{' not in a else a.split('(')[0].split('{')[0] + '(x)'), verbs[row['verb']]


def test_every_command_atom_is_one_deed_or_a_question():
    s, seen = of.Skills(DEVICES), 0
    for d, pred, entry in atoms():
        got = s.of(d, pred)
        assert got == (tuple(entry) if isinstance(entry, list) else entry), (d, pred)
        seen += 1
    assert seen >= 41


def test_on_and_off_are_verbs_not_booleans(feed):
    """YAML reads a plain ON as true: every ON and OFF was unmapped when the files were read that way."""
    for d, on, off, cls in (('devices', 'cmd(turn_on)', 'cmd(turn_off)', 'lighting'), ('air', 'cmd_air_on(x)', 'cmd_air_off(x)', 'airing')):
        assert feed.skills.of(d, on) == ('begin', cls) and feed.skills.of(d, off) == ('end', cls)


def test_what_is_two_deeds_is_never_guessed(feed):
    feed.skills.deeds[('air', 'cmd_both')] = {'A': ('begin', 'airing'), 'B': ('end', 'airing')}
    r = feed.ask('air', 'cmd_both(x)', 'voice')
    assert r['decision'] == 'unmapped' and 'deed' not in r


def test_an_unknown_atom_and_package_are_unmapped_and_questions_are_not_asked(feed):
    assert feed.ask('devices', 'cmd_explode(x)', 'voice')['decision'] == 'unmapped'
    assert feed.ask('nobody', 'cmd(turn_on)', 'voice')['decision'] == 'unmapped'
    assert feed.ask('comfort', 'cmd_comfort(bedroom)', 'voice')['decision'] == 'reads'   # its own reading; it also sets a goal now
    assert feed.ask('habits', 'anything', 'voice')['decision'] == 'replays'


def test_every_skill_gets_an_answer(feed):
    """Mild deeds go. An explicit owner request supplies consent for Agenda REMOVE, forgetting a routine, and opening a door."""
    got = {}
    for d, pred, entry in atoms():
        if isinstance(entry, list):
            got[(d, pred)] = (feed.ask(d, pred, 'voice')['decision'], tuple(entry))
    assert {k: v for k, v in got.items() if v[0] not in ('go', 'held_nothing_against')} == {}
    held = sorted(k for k, v in got.items() if v[0] == 'held_nothing_against')   # opening a door: it lets people in
    assert held == [('agenda', 'cmd_remove(my_tasks)'), ('agenda', 'cmd_remove(x)'), ('devices', 'cmd(open)'),
                    ('routines', 'cmd_retire'), ('told', 'cmd_forget(x)')]


def test_the_origin_is_kept_and_the_rules_never_see_it(feed):
    """Open permissions: one role for all, and who it really was beside it."""
    rs = [feed.ask('air', 'cmd_air_on(u1)', o) for o in ('voice', 'task', 'message', 'nina', 'somebody')]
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
    feed.skills.deeds[('music', 'cmd_odd')] = {'X': ('begin', 'bathing')}      # applies, and is not marked
    feed.skills.deeds[('music', 'cmd_silly')] = {'X': ('pause', 'rain')}       # makes no sense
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
    air = ('air', 'cmd_air_on(u1)')
    assert ends(feed, [air], {}, {'done(on)': 1}) == [('ended', 'sent')]
    assert not feed.director.memory and not feed.open
    assert ends(feed, [air], {}, {'refused(on)': 1}) == [('ended', 'refused')]
    assert not feed.director.memory


def test_an_old_outcome_is_not_this_requests(feed):
    assert ends(feed, [('air', 'cmd_air_on(u1)')], {'done(on)': 1}, {'done(on)': 1}) == []
    assert len(feed.open) == 1 and not feed.director.memory
    feed.before(lambda m: {'done(on)': 1})
    feed.after(feed.WAIT, lambda m: {'done(on)': 1})
    assert feed.seen[-1]['outcome'] == 'none' and not feed.open and not feed.director.memory


def test_two_requests_are_never_mixed_up(feed):
    two = [('air', 'cmd_air_on(u1)'), ('air', 'cmd_air_on(u2)')]
    assert ends(feed, two, {}, {'done(on)': 2}) == [('ended', 'sent')] * 2
    feed.director.memory.clear()
    assert ends(feed, two, {}, {'done(on)': 1, 'refused(on)': 1}) == [('ended', 'unmatched')]
    assert ends(feed, two, {}, {'done(on)': 1}) == [('ended', 'unmatched')]
    assert not feed.director.memory and not feed.open


def test_each_package_says_it_in_its_own_words(feed):
    said = feed.skills.ends
    assert said['music'] == {'ok': 'done', 'no': 'refused'} and said['air']['done'] == 'done'
    assert ends(feed, [('music', 'cmd_play(g1)')], {}, {'ok(music)': 1}) == [('ended', 'sent')]


def test_only_the_world_receipt_for_the_request_notes_it_once(feed):
    bedroom = feed.ask('air', 'cmd_air_on(u1)', 'voice', request_id='bedroom')
    living_room = feed.ask('air', 'cmd_air_on(u2)', 'voice', request_id='living-room')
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
    assert [rec['atom'] for _, rec in noted] == ['cmd_air_on(u1)']
    k, rec = noted[0]
    assert rec['receipt']['Key'] == 'u1.power'
    assert rec['receipt']['End'] == 'confirmed'
    assert rec['memory'] == {'going(airing)': 1}
    assert any(x['k'] < k and x['ontology'].get('outcome') == 'sent' for x in rows if 'ontology' in x)
    assert any(x['ontology'].get('atom') == 'cmd_air_on(u2)' and x['ontology'].get('outcome') == 'expired'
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
