"""The authority unit (ontology/policy/authority): a composition in which she tells people apart takes it in place of
security's five rules that let a yes through. Checked here, on what the compiler grounds and what the rules conclude:

  1. every question that can be asked is decided for every person's role: their yes counts or it is not theirs, never
     both and never neither (allowed and barred are two tables; a deed missing from both would leave a yes unanswered
     for ever);
  2. every person's role either keeps an "always" or has it for this once, never both and never neither;
  3. the rules the unit's world leaves out of security are the ones its header names, and they are every rule of
     security that releases a held call or takes a consent on an answer or a request (a rule added to security later
     fails here until somebody decides whether the car's composition lets it through);
  4. with the owner asking and answering, every trace of security concludes in this unit's world what it concludes in
     security's own: where she cannot tell people apart nothing is different (subject nina-roles-cabin, decision 2);
  5. her composition in a car (workspaces/car) is her personality's but for this and for her routines, one member more:
     its director's text differs from her personality's director in the lines that take the unit and those that declare
     the routines, and in nothing else; habits has one extra instance and its director's rules are
     her personality's less the five, plus authority, driving and the cabin rules.
"""
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pysim  # noqa: E402

METISC = os.environ.get('METISC') or str(HERE / '../../perotheia-packages/metis-lang/src/metisc')
UNIT = HERE / 'policy' / 'authority'
SECURITY = HERE / 'policy' / 'security'
PEOPLE = {'owner', 'member', 'guest'}
# by_owner_near is the office's: the owner's paired phone near her is the office's consent. It reads two things only
# an office's host tells (owner_near, office_consent), so it is left standing.
NOT_AN_ANSWER = {'by_owner_near'}


def ground(world):
    """rule → the bindings of each of its ground events, read off the compiler's grounding."""
    out = subprocess.run([METISC, '--wire', str(world)], check=True, capture_output=True, text=True,
                         env=dict(os.environ, METIS_CATALOG=str(world.parent))).stdout
    rules = {}
    for line in out.splitlines():
        if line.startswith('E '):
            name = line.split(' ; ')[0].split()[-1]
            rules.setdefault(name.split('[')[0], []).append(dict(re.findall(r'(\w+)=(\w+)', name)))
    return rules


G = None


def grounded():
    global G
    if G is None:
        G = ground(UNIT / 'sim' / 'world.llp')
    return G


def test_every_question_is_decided_for_every_persons_role():
    g = grounded()
    asked = {(b['D'], b['K']) for b in g['timed_out']}          # every deed on every class a question can be about
    theirs = {(b['R'], b['D'], b['K']) for b in g['vouched']}
    not_theirs = {(b['R'], b['D'], b['K']) for b in g['not_their_yes']}
    assert {r for r, _, _ in theirs | not_theirs} == PEOPLE
    want = {(r, d, k) for r in PEOPLE for d, k in asked}
    assert not theirs & not_theirs, sorted(theirs & not_theirs)[:5]
    assert theirs | not_theirs == want, sorted(want - theirs - not_theirs)[:10]
    # ... and the same for an "always", and for a question her own rules ask
    always = {(b['R'], b['D'], b['K']) for b in g['vouched_always'] + g['vouched_once']}
    assert always == theirs
    assert {(b['R'], b['D'], b['K']) for b in g['not_their_always']} == not_theirs
    assert {(b['R'], b['D'], b['K']) for b in g['vouched_rules']} == theirs
    assert {(b['R'], b['D'], b['K']) for b in g['vouched_rules_always']} == theirs
    assert {(b['R'], b['D'], b['K']) for b in g['by_their_request']} == theirs


def test_every_persons_always_is_kept_or_for_this_once():
    g = grounded()
    kept = {b['R'] for b in g['vouched_always']}
    once = {b['R'] for b in g['vouched_once']}
    assert not kept & once
    assert kept | once == PEOPLE
    assert once == {'guest'}        # somebody here for a ride leaves no standing permission (ivx-controller, 2026-12-22)


def rules_of(text):
    """name → (premises, effects) of every stage rule in a unit's text."""
    text = re.sub(r'%.*', '', text)
    return {n: (b, h) for n, b, h in re.findall(r'^\s*(\w+) \[\w+\] : (.*?) -o (.*?)\.\s*$', text, re.M)}


def hidden(world):
    m = re.search(r'include "[^"]*" hiding \(([^)]*)\)', world.read_text())
    return set(m.group(1).split()) if m else set()


def test_the_rules_left_out_are_the_ones_that_let_a_yes_through():
    left_out = hidden(UNIT / 'sim' / 'world.llp')
    assert left_out == hidden(UNIT / 'sim' / 'fixture-interlock' / 'world.llp')
    assert left_out == hidden(UNIT / 'authority.llp')            # the line a composition copies, in the unit's header
    sec = rules_of((SECURITY / 'security.llp').read_text())
    lets_through = {n for n, (_, head) in sec.items() if re.search(r'\b(release|release_always|consented)\(', head)}
    assert lets_through - NOT_AN_ANSWER == left_out
    g = grounded()
    assert not left_out & set(g), 'a rule left out is still grounded'
    # each rule of the unit that lets a yes through reads the role of whoever gave it and whether it is theirs
    mine = rules_of((UNIT / 'authority.llp').read_text())
    through = {n for n, (_, head) in mine.items() if re.search(r'\b(release|release_always|consented)\(', head)}
    assert len(through) == 6
    for n in through:
        body = mine[n][0]
        assert re.search(r'\$(asker\(R\)|answerer\(D, K, R\)) \* people_role\(R\) \* authorized\(R, D\)', body), n   # the answerer's role names its question
    # ... and each restates one of security's, premise for premise, with only that check added
    pairs = {'by_their_request': 'by_request', 'vouched': 'answered', 'vouched_rules': 'answered_rules',
             'vouched_always': 'answered_always', 'vouched_rules_always': 'answered_rules_always'}
    for new, old in pairs.items():
        added = re.sub(r' \* \$(asker\(R\)|answerer\(D, K, R\)) \* people_role\(R\) \* authorized\(R, D\)( \* keeps_always\(R\))?', '', mine[new][0])
        assert (added, mine[new][1]) == sec[old], (new, old)


def security_traces():
    return sorted((SECURITY / 'sim').glob('*.repl'))


def test_with_the_owners_role_security_concludes_what_it_did():
    scripts, want = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for s in security_traces():
            text = s.read_text()
            roles = '' if re.search(r'^assert asker\(', text, re.M) else 'assert asker(owner)\n'
            # the owner's role with each yes and each always, naming its question
            text = re.sub(r'^(assert confirm_(?:given|always)\((\w+),(\w+),\w+\))$', r'\1\nassert answerer(\2,\3,owner)', text, flags=re.M)
            p = Path(tmp) / s.name
            p.write_text(roles + text)
            scripts.append(str(p))
            want.append([a for a in s.with_suffix('.out').read_text().split('---\n')])
        assert len(scripts) >= 22
        states = pysim.trace_states(str(UNIT / 'sim' / 'world.llp'), scripts)
    n = len(pysim.SEEDS)
    for i, s in enumerate(security_traces()):
        for atoms, err in states[i * n:(i + 1) * n]:
            assert atoms is not None, (s.name, err)
            got = ''.join(a + '\n' for a in atoms if a != 'asker(owner) 1' and not a.startswith('answerer('))
            permitted = [''.join(l + '\n' for l in w.splitlines() if l != 'asker(owner) 1') for w in want[i]]
            assert got in permitted, (s.name, got, permitted)


def test_control_without_a_role_the_same_traces_release_nothing():
    """CONTROL of the test above: the role taken away again, no trace of security in which a person's yes or a
    person's own request let a call go concludes it here (so the test above passes because of the role)."""
    scripts, names = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for s in security_traces():
            text, out = s.read_text(), s.with_suffix('.out').read_text()
            if not re.search(r'^(release|release_always|consented)\(', out, re.M) or 'owner_near' in text:
                continue
            p = Path(tmp) / s.name
            p.write_text(re.sub(r'^assert asker\(.*\n', '', text, flags=re.M))
            scripts.append(str(p))
            names.append(s.name)
        assert len(scripts) >= 5, names
        states = pysim.trace_states(str(UNIT / 'sim' / 'world.llp'), scripts)
    for (atoms, err), name in zip(states[::len(pysim.SEEDS)], names):
        assert atoms is not None, (name, err)
        assert not [a for a in atoms if re.match(r'(release|release_always|consented)\(', a)], (name, atoms)


CAR = HERE.parent / 'workspaces' / 'car' / 'domains'
PERSONALITY = HERE.parent / 'workspaces' / 'personality' / 'domains'
YES_LEFT_OUT = ['answered', 'answered_always', 'answered_rules', 'answered_rules_always', 'by_request']
# ontology/policy/concern: a warning goes through her one gate, in place of the rules that tell one at home
TOLD_AT_HOME = ['alert_again', 'alert_over', 'tell_harm', 'tell_warned']
LEFT_OUT = sorted(YES_LEFT_OUT + TOLD_AT_HOME)
THE_UNITS = {'by_their_request', 'vouched', 'vouched_rules', 'vouched_always', 'vouched_once', 'vouched_rules_always',
             'not_their_yes', 'not_their_always'}
DRIVING = {'put_shown', 'put_spoken'}   # ontology/policy/driving: how a question is put, by the car's state
# what a cabin adds to her ways (Volume III): units only a car's director takes, in the order it includes them
CABIN = ['classes/car', 'behavior/outcome/outcome', 'behavior/credit/credit', 'behavior/surmise/surmise', 'behavior/cabin/cabin', 'behavior/cabin/facts',
         'behavior/courtesy/courtesy', 'policy/moment/moment', 'policy/moment/facts', 'policy/concern/concern', 'policy/concern/facts',
         'policy/wakefulness/wakefulness', 'policy/wakefulness/facts', 'policy/helm/helm', 'policy/helm/facts', 'behavior/moot/moot',
         'policy/standing/standing',
         'policy/latch/latch', 'policy/latch/facts', 'policy/latch/conditions', 'policy/unwatched/unwatched', 'policy/unwatched/facts',
         'policy/accounts/accounts', 'policy/accounts/facts', 'policy/amiss/amiss', 'policy/amiss/rows',
         'policy/listener/listener', 'policy/listener/facts',
         'policy/sharing/sharing', 'policy/sharing/facts',
         'policy/later/later', 'policy/later/facts',
         'policy/location/location', 'policy/location/facts',
         'policy/confidence/confidence', 'policy/confidence/facts',
         'policy/audience_leave/audience_leave', 'policy/audience_leave/facts',
         'policy/outstanding/outstanding', 'policy/outstanding/facts',
         'policy/referent/referent', 'policy/referent/facts',
         'policy/forecast/forecast', 'policy/fit/fit', 'policy/fit/facts', 'policy/road_offer/road_offer',
         'policy/faults/faults', 'policy/faults/facts']


def cabin_rules():
    """→ the names of the cabin units' rules, read off their own files."""
    return {n for u in CABIN for n in re.findall(r'^\s*(?:qui )?(\w+) \[dyn\] :', (HERE / (u + '.llp')).read_text(), re.M)}


# her routines in a car (devices/routines): what a specialist more is in the director's text, and in its rows
ROUTINES = ['+specialist(routines).', '+handles(routines, ask_routines).', '+#init inactive(routines) 1', '+#init age_of(routines,a0) 1']


def test_the_cars_director_is_her_personalitys_but_for_the_unit():
    code = lambda p: [l for l in (p / 'director' / 'director.llp').read_text().splitlines()
                      if not l.startswith('%') and not l.startswith('provenance ')]
    diff = [l for l in difflib.unified_diff(code(PERSONALITY), code(CAR), lineterm='', n=0)
            if l[:1] in '+-' and l[:3] not in ('+++', '---')]
    kinds = [l for l in diff if re.match(r'[+-]type kind ', l)]
    assert len(kinds) == 2 and kinds[1][1:].replace('ask_routines ', '') == kinds[0][1:], kinds
    assert [l for l in diff if l in ROUTINES] == ROUTINES, diff
    diff = [l for l in diff if l not in ROUTINES and l not in kinds]
    assert len(diff) == 7 + len(CABIN), diff
    assert diff[0] == '-include "ontology/ontology.llp".'
    m = re.fullmatch(r'\+include "ontology/ontology.llp" hiding \(([\w ]+)\)\.', diff[1])
    assert m and sorted(m.group(1).split()) == LEFT_OUT, diff[1]
    assert diff[2:] == ['+include "ontology/policy/authority/authority.llp".', '+include "ontology/policy/authority/facts.llp".',
                        '+include "ontology/policy/driving/driving.llp".', '+include "ontology/policy/driving/facts.llp".',
                        *(f'+include "ontology/{u}.llp".' for u in CABIN),
                         '+include "ontology/behavior/attention/intents.llp".']
    assert set(YES_LEFT_OUT) == hidden(UNIT / 'authority.llp')
    assert set(TOLD_AT_HOME) == set(re.search(r'hiding \(([\w ]+)\)', (HERE / 'policy/concern/concern.llp').read_text()).group(1).split())
    for f in ('composition.yaml', 'director/domain.yaml'):
        rows = lambda p: [l for l in (p / f).read_text().splitlines() if not l.startswith('#') and not l.startswith('name:')]
        assert [re.sub(r'(, ask_|, )routines\b', '', l) for l in rows(CAR)] == rows(PERSONALITY), f
    # Keep the capacity include relative to this car even in a source run that resolves symlinks.
    assert (CAR / 'capacity.llp').read_bytes() == (PERSONALITY / 'capacity.llp').read_bytes()
    assert (CAR / 'routines' / 'port.llp').read_bytes() == (HERE.parent / 'devices' / 'routines' / 'port.llp').read_bytes()
    code = lambda p: [l for l in p.read_text().splitlines() if not l.startswith(('include ', '%'))]
    assert code(CAR / 'routines' / 'routines.llp') == code(HERE.parent / 'devices' / 'routines' / 'routines.llp'), "the routines' rules are Live's"


def build(folder):
    """→ the image's directory, built in place as certification builds it (the caller removes build/)."""
    shutil.rmtree(folder / 'build', ignore_errors=True)
    env = {k: v for k, v in os.environ.items() if k != 'METIS_CATALOG'}
    out = subprocess.run([METISC, 'build', '.'], cwd=folder, capture_output=True, text=True,
                         env=dict(env, METIS_HOME=str(HERE.parent))).stdout
    m = re.search(r'^image (\w+) v-([0-9a-f]+)', out, re.M)
    assert m, out[-600:]
    return folder / 'build' / ('%s.image.v-%s' % m.groups()), m.group(2)


def test_the_cars_image_is_her_personalitys_but_for_who_may_say_yes():
    try:
        car, car_hash = build(CAR)
        hers, her_hash = build(PERSONALITY)
        assert car_hash == (CAR / 'image.golden').read_text().strip()
        assert her_hash == (PERSONALITY / 'image.golden').read_text().strip()     # hers did not move for the car's sake
        members = sorted(p.name for p in (car / 'members').iterdir())
        assert members == sorted([p.name for p in (hers / 'members').iterdir()] + ['routines'])
        for m in members:
            if m in ('director', 'routines'):
                continue
            if m == 'habits':    # one instance more, as at home: a routine is never "again" (shared/again.llp)
                wire = lambda image: (image / 'members' / m / 'ground.wire').read_text().splitlines()
                more = [l for l in wire(car) if l not in wire(hers)]
                assert len(more) == 1 and 'replay_once[D=routines]' in more[0], more
                assert [l for l in wire(car) if l != more[0]] == wire(hers)
                continue
            for f in sorted((car / 'members' / m).iterdir()):
                assert f.read_bytes() == (hers / 'members' / m / f.name).read_bytes(), (m, f.name)
        names = lambda image: {r['name'] if isinstance(r, dict) else r
                               for r in json.loads((image / 'members' / 'director' / 'sidecar.json').read_text())['rules']}
        assert names(hers) - names(car) == set(LEFT_OUT)
        assert names(car) - names(hers) == THE_UNITS | DRIVING | cabin_rules()
        lock = (car / 'image.lock').read_text()
        assert re.search(r'"hiding": \[%s\]' % ', '.join('"%s"' % n for n in LEFT_OUT), lock), 'the lock names the rules left out'
        side = lambda image: json.loads((image / 'members' / 'director' / 'sidecar.json').read_text())
        for k in ('stages', 'steps', 'queries', 'extensions'):
            assert side(car).get(k) == side(hers).get(k), k
        # the classes only a port brings are dropped alike, but for the two her cabin's rules can bring about themselves
        # (behavior/cabin: what ends mist, what ends spray) and the one a seat's place stands under (classes/car)
        assert set(side(hers)['pruned']) - set(side(car)['pruned']) == {'demisting', 'wiping', 'adjusting'}
        assert set(side(car)['pruned']) <= set(side(hers)['pruned'])
        assert side(car)['init'] == dict(side(hers)['init'], **{'inactive(routines)': 1, 'age_of(routines,a0)': 1})
    finally:
        shutil.rmtree(CAR / 'build', ignore_errors=True)
        shutil.rmtree(PERSONALITY / 'build', ignore_errors=True)


def test_a_level_can_move_to_any_other():
    """behavior/moot: a link takes no inequality, so its table lists the pairs; a level added must be added there."""
    levels = re.search(r'type level \{([\w ]+)\}', (HERE / 'behavior/qualities/facts.llp').read_text()).group(1).split()
    moved = set(re.findall(r'(?<!bwd )moved\((\w+), (\w+)\)\.', (HERE / 'behavior/moot/moot.llp').read_text()))
    assert moved == {(a, b) for a in levels for b in levels if a != b}


def test_every_wish_asks_something_of_a_driver_or_makes_it_easier():
    """policy/helm: falling asleep takes the one kind back and leaves the other, so no deed of driving is both. Every
    thing of the road a wish can be about has one, each is said of a class and a deed of hers and the unit has no word
    of its own for them, and no deed of hers applies to one of these classes: a port that offers it is refused."""
    bare = lambda p: re.sub(r'%.*', '', (HERE / p).read_text())
    text, tree = bare('policy/helm/facts.llp'), bare('classes/car.llp')
    things = set(re.search(r'^type car_driving < class \{([^}]+)\}', tree, re.M).group(1).split())
    deeds = set(re.search(r'^type deed \{([^}]+)\}', bare('behavior/activity/facts.llp'), re.M).group(1).split())
    hard, easy = (set(re.findall(kind + r'\((\w+),\s*(\w+)\)\.', text)) for kind in ('demanding', 'restful'))
    assert len(hard | easy) == 10 and not hard & easy
    assert {k for _, k in hard | easy} == things and {d for d, _ in hard | easy} <= deeds
    assert 'type manoeuvre' not in text + bare('policy/helm/helm.llp')
    up = dict(re.findall(r'sub_class\((\w+),\s*(\w+)\)', tree))
    assert {up[k] for k in things} == {'occurrence'}
    applied = {k for p in HERE.glob('*/*/facts.llp') for k in re.findall(r'\b(?:applies|mild|lasting)\(\w+,\s*(\w+)\)', bare(p.relative_to(HERE)))}
    assert {'activity', 'function'} <= applied                           # CONTROL
    assert not applied & (things | {'occurrence', 'thing'})


def test_fault_groups_have_one_advice_and_every_two_members_differ():
    """A group that compounds has one advice; every two systems under it are stated as different, once; no system
    stands under two groups; and every system is one of her vocabulary's (classes/car.llp)."""
    from itertools import combinations
    tree = re.sub(r'%.*', '', (HERE / 'classes/car.llp').read_text())
    facts = re.sub(r'%.*', '', (HERE / 'policy/faults/facts.llp').read_text())
    assert not re.search(r'sub_class|disjoint|car_system', facts), 'the systems are said once, in her vocabulary'
    systems = {w for t in re.findall(r'type car_(?:system < class|group < car_system) \{([\w\s]+)\}', tree) for w in t.split()}
    floors = re.findall(r'compounds\((\w+),\s*(\w+)\)', facts)
    assert floors and all(d == 'stop' for _, d in floors) and len({g for g, _ in floors}) == len(floors)
    under = {}
    for k, j in re.findall(r'sub_class\((\w+),\s*(\w+)\)', tree):
        if k not in systems and j not in systems:
            continue                                     # the cable's lock, a seat's place
        assert k in systems and (j in systems or j == 'function'), (k, j)
        assert k not in under, f'{k} stands under two classes'
        under[k] = j
    assert set(under) == systems, 'a system with no class above it, or one above it that is none'
    stated = [tuple(sorted(p)) for p in re.findall(r'disjoint\((\w+),\s*(\w+)\)', tree) if set(p) & systems]
    assert len(stated) == len(set(stated)), 'a pair stated twice'
    want = set()
    for g, _ in floors:
        members = sorted(k for k, j in under.items() if j == g)
        assert len(members) > 1, f'{g} compounds and has fewer than two systems'
        want |= set(combinations(members, 2))
    assert set(stated) == want, (sorted(set(stated) ^ want))


def test_no_fault_rule_names_a_system():
    """The rules speak of a system P and its group G; a class's name is in the tables only."""
    tree = re.sub(r'%.*', '', (HERE / 'classes/car.llp').read_text())
    systems = {w for t in re.findall(r'type car_(?:system < class|group < car_system) \{([\w\s]+)\}', tree) for w in t.split()}
    rules = re.sub(r'%.*', '', (HERE / 'policy/faults/faults.llp').read_text())
    named = sorted(w for w in set(re.findall(r'\b[a-z_]+\b', rules)) if w in systems)
    assert not named, named
