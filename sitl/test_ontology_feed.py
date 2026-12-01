"""The ontology's feed (ontology_feed.py, RUNTIME step 1): the mapping, one question a beat, the three kinds of answer."""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ontology_feed as of  # noqa: E402

ROOT = of.ROOT
DEVICES = ROOT / 'devices'
PROGRAM = DEVICES / 'director/director.llp'
pytestmark = pytest.mark.skipif(not os.path.exists(of.metisc()), reason='no metisc')


@pytest.fixture
def feed():
    log = []
    f = of.Feed(PROGRAM, DEVICES, log.append)
    f.seen = log
    return f


def atoms():
    """(member, command atom, its verb's entry in skills.yaml) of every verb of every package."""
    sk = of.words(ROOT / 'ontology/skills.yaml')
    for d, verbs in sk.items():
        if isinstance(verbs, dict):
            for row in of.words(DEVICES / d / 'intent.yaml')['map']:
                yield d, row['atom'].split('(')[0].split('{')[0], verbs[row['verb']]


def test_every_command_atom_is_one_deed_or_a_question():
    s, seen = of.Skills(DEVICES), 0
    for d, pred, entry in atoms():
        got = s.of(d, pred + '(x)')
        assert got == (tuple(entry) if isinstance(entry, list) else entry), (d, pred)
        seen += 1
    assert seen >= 41


def test_on_and_off_are_verbs_not_booleans(feed):
    """YAML reads a plain ON as true: every ON and OFF was unmapped when the files were read that way."""
    for d, on, off, cls in (('lights', 'cmd_light_on', 'cmd_light_off', 'lighting'), ('air', 'cmd_air_on', 'cmd_air_off', 'airing')):
        assert feed.skills.of(d, on + '(x)') == ('begin', cls) and feed.skills.of(d, off + '(x)') == ('end', cls)


def test_what_is_two_deeds_is_never_guessed(feed):
    feed.skills.deeds[('lights', 'cmd_both')] = {'A': ('begin', 'lighting'), 'B': ('end', 'lighting')}
    r = feed.ask('lights', 'cmd_both(x)', 'voice')
    assert r['decision'] == 'unmapped' and 'deed' not in r


def test_an_unknown_atom_and_package_are_unmapped_and_questions_are_not_asked(feed):
    assert feed.ask('lights', 'cmd_explode(x)', 'voice')['decision'] == 'unmapped'
    assert feed.ask('nobody', 'cmd_light_on(x)', 'voice')['decision'] == 'unmapped'
    assert feed.ask('comfort', 'anything', 'voice')['decision'] == 'reads'
    assert feed.ask('habits', 'anything', 'voice')['decision'] == 'replays'


def test_every_skill_gets_an_answer(feed):
    """go for each deed easily taken back; the one lasting deed (agenda's REMOVE) held, nothing against it."""
    got = {}
    for d, pred, entry in atoms():
        if isinstance(entry, list):
            got[(d, pred)] = (feed.ask(d, pred + '(x)', 'voice')['decision'], tuple(entry))
    assert {k: v for k, v in got.items() if v[0] not in ('go', 'held_nothing_against')} == {}
    assert [k for k, v in got.items() if v[0] == 'held_nothing_against'] == [('agenda', 'cmd_remove')]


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


def test_only_what_was_done_is_remembered(feed):
    r = feed.ask('music', 'cmd_play(g1)', 'voice')
    assert r['decision'] == 'go' and not feed.director.memory
    assert feed.done(r)['memory'] == {'going(music)': 1}
    assert feed.done(feed.ask('music', 'cmd_off', 'voice'))['memory'] == {}


def test_a_failure_is_not_a_no_and_changes_nothing(feed, monkeypatch):
    feed.done(feed.ask('music', 'cmd_play(g1)', 'voice'))
    before = dict(feed.director.memory)
    monkeypatch.setenv('METISC', '/nonexistent/metisc')
    r = feed.ask('music', 'cmd_off', 'voice')
    assert r['decision'] == 'director_failed' and dict(feed.director.memory) == before
    monkeypatch.undo()
    assert feed.ask('music', 'cmd_off', 'voice')['decision'] == 'go'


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


def test_an_outcome_is_noted_once_and_a_refusal_is_not(feed):
    air = ('air', 'cmd_air_on(u1)')
    assert ends(feed, [air], {}, {'done(on)': 1}) == [('noted', None)]
    assert feed.director.memory == {'going(airing)': 1} and not feed.open
    assert ends(feed, [air], {}, {'refused(on)': 1}) == [('ended', 'refused')]
    assert feed.director.memory == {'going(airing)': 1}


def test_an_old_outcome_is_not_this_requests(feed):
    assert ends(feed, [('air', 'cmd_air_on(u1)')], {'done(on)': 1}, {'done(on)': 1}) == []
    assert len(feed.open) == 1 and not feed.director.memory
    feed.before(lambda m: {'done(on)': 1})
    feed.after(feed.WAIT, lambda m: {'done(on)': 1})
    assert feed.seen[-1]['outcome'] == 'none' and not feed.open and not feed.director.memory


def test_two_requests_are_never_mixed_up(feed):
    two = [('air', 'cmd_air_on(u1)'), ('air', 'cmd_air_on(u2)')]
    assert ends(feed, two, {}, {'done(on)': 2}) == [('noted', None)] * 2
    feed.director.memory.clear()
    assert ends(feed, two, {}, {'done(on)': 1, 'refused(on)': 1}) == [('ended', 'unmatched')]
    assert ends(feed, two, {}, {'done(on)': 1}) == [('ended', 'unmatched')]
    assert not feed.director.memory and not feed.open


def test_each_package_says_it_in_its_own_words(feed):
    said = feed.skills.ends
    assert said['music'] == {'ok': 'done', 'no': 'refused'} and said['air']['done'] == 'done'
    assert ends(feed, [('music', 'cmd_play(g1)')], {}, {'ok(music)': 1}) == [('noted', None)]


@pytest.mark.xfail(strict=True, reason='RUNTIME 1.1 notes an act when its call ends done; for a device that is only '
                                       '"sent". Before step 2: noted comes with the reading that confirms it')
def test_a_device_that_did_not_obey_is_not_remembered_as_running(tmp_path):
    """b01-c02-ventilation: u2 takes the call and does not move, and Nina must not say it runs."""
    import json
    import subprocess
    sc = ROOT / 'workspaces/home/scenarios/devices/b01-c02-ventilation.yaml'
    r = subprocess.run([str(ROOT / 'sitl/run.sh'), str(sc), '--ontology', '--out', str(tmp_path)], capture_output=True, text=True)
    assert r.stdout.strip().startswith('{'), r.stderr[-300:]
    run = json.loads(r.stdout[:r.stdout.rindex('}') + 1])['run']
    rows = [json.loads(line) for line in (tmp_path / run / 'events.jsonl').open()]
    noted = [x['ontology'] for x in rows if x.get('ontology', {}).get('kind') == 'noted']
    if not noted:
        pytest.fail('CONTROL: nothing was noted at all')
    assert noted[-1]['memory'] == {'going(airing)': 1}
