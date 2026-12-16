"""Every joint.yaml passes, and the check finds what is wrong: in a step, in a port, and in itself."""
import copy
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ports  # noqa: E402
import joint  # noqa: E402
import slots  # noqa: E402

DEVICES = os.path.join(HERE, '..', 'devices')
LIGHTS = os.path.join(HERE, 'testdata', 'lights', 'lights')   # the retired lights, frozen (testdata/lights/README.md)
ALL = sorted(d for d in os.listdir(DEVICES) if os.path.isfile(os.path.join(DEVICES, d, 'joint.yaml')))


@pytest.mark.parametrize('domain', ALL)
def test_the_domain_and_the_ontology_together(domain):
    out, j = joint.run(os.path.join(DEVICES, domain))
    assert out and [x for x in out if x[1]] == []
    said = {s['ask'] for s in ports.words(os.path.join(DEVICES, domain, 'joint.yaml'))['steps'] if 'ask' in s}
    verbs = {v['verb'] for v in j.intent['verbs']} if j.b.get('kind') in ('reads', 'replays') else set()
    assert said >= set(j.b.get('offers') or {}) | verbs, 'a verb of its is never asked'


@pytest.mark.parametrize('domain', ['timers', 'music', 'habits', 'temperament', 'escalate'])
def test_unbound_persona_member_and_ontology(domain):
    folder = os.path.join(HERE, '..', 'workspaces', 'persona', 'domains', domain)
    results, _ = joint.run(folder)
    assert results and not [errors for _, errors in results if errors]


def test_every_ported_domain_has_one():
    assert [d for d in ports.of(DEVICES) if d not in ALL] == []


ON = {'say': 'on', 'ask': 'ON', 'as': 'owner', 'slots': {'device': 'l1'}, 'answer': 'go', 'rule': 'light_on[L=l1]', 'ends': 'done', 'going': {}}


def wrong(*steps):
    return '; '.join(w for _, ws in joint.run(LIGHTS, [copy.deepcopy(s) for s in steps])[0] for w in ws)


def test_the_right_step_is_right():
    assert wrong(ON) == ''


@pytest.mark.parametrize('change, says', [
    ({'answer': 'held'}, 'answer go'),
    ({'as': 'service'}, 'answer turned_away'),
    ({'as': 'burglar'}, 'no atom any rule of the ontology'),
    ({'rule': 'light_on[L=l2]'}, 'rule light_on[L=l1]'),
    ({'slots': {'device': 'l2'}}, 'rule light_on[L=l2]'),
    ({'slots': {}}, 'no command of ON'),
    ({'ends': 'refused'}, 'ends done'),
    ({'going': {'lighting': '1'}}, 'going {}'),
    ({'ask': 'DIM'}, 'no verb of its port'),
    ({'nswer': 'go'}, 'the step itself'),
    ({'beat': 'true'}, 'the step itself'),
])
def test_a_wrong_step_is_found(change, says):
    assert says in wrong({**ON, **change}), wrong({**ON, **change})


@pytest.mark.parametrize('gone', ['answer', 'rule', 'ends'])
def test_a_step_that_leaves_something_out_is_wrong(gone):
    assert 'does not say its ' + gone in wrong({k: v for k, v in ON.items() if k != gone})


@pytest.mark.parametrize('atom', ['+of_lights(r2)', '+light_lit(l99)', '+lihgt_lit(l1)', 'light_lit(l1)'])
def test_an_atom_nothing_would_read_is_wrong(atom):
    assert 'no atom any rule of the domain' in wrong({'say': 'x', 'world': [atom]})
    assert wrong({'say': 'x', 'world': ['+light_missing(l1)']}) == ''


def test_a_note_written_by_hand_is_held_to_the_rules_words_too():
    for atom in ('noted(begin,lihgting)', 'noted(set,lighting)'):
        assert 'no atom any rule of the ontology' in wrong({'say': 'x', 'tell': [atom], 'says': []})
    assert wrong({'say': 'x', 'tell': ['noted(begin,lighting)'], 'says': [], 'going': {'lighting': '1'}}) == ''


def test_only_an_edge_about_a_quality_left_to_a_domain_may_be_read_by_no_rule():
    for level in ('high', 'low'):
        assert wrong({'say': 'x', 'tell': ['became(humidity,here,%s)' % level], 'says': []}) == ''
    for atom in ('became(humidity,here,damp)', 'became(humidity,upstairs,high)', 'became(humidty,here,high)', 'became(warmth,here,high)',
                 'became(humidity,here)', 'why(humidity,damp)', 'level_is(humidity,outside,damp)', 'turned(humidity,here,high)'):
        assert 'no atom any rule of the ontology' in wrong({'say': 'x', 'tell': [atom], 'says': []}), atom


def test_the_rule_is_the_one_that_made_the_outcome_and_not_the_last_that_fired():
    j = joint.Joint(os.path.join(DEVICES, 'timers'))
    assert j.act('cmd_timer')[1] == 'done'
    fired, _ = j.domain.beat(['cmd_timers_off'])
    assert fired[0] == 'cancel_all' and fired[-1].startswith('cancel[')   # the control: the last one is another
    assert j.act('cmd_timers_off') == ('cancel_all', 'done')


def test_a_step_may_say_every_rule_that_fired_in_its_beat_in_order():
    assert wrong({**ON, 'fired': ['light_on[L=l1]']}) == ''
    assert 'fired [\'light_on[L=l1]\'], not' in wrong({**ON, 'fired': ['light_on[L=l1]', 'light_on[L=l2]']})   # one too many
    assert 'fired [\'light_on[L=l1]\'], not' in wrong({**ON, 'fired': []})                                    # none said
    assert 'fired is for an ask or a beat' in wrong({'say': 'x', 'world': [], 'fired': []})


def test_one_offer_takes_anothers_place_in_one_beat_and_the_rule_names_only_what_is_wanted():
    # the taste's rules (devices/taste_domain.llp): retake (output_domain.llp) says what is wanted; what was on gives
    # way; the wanted takes over
    j = joint.Joint(os.path.join(DEVICES, 'music'))
    assert j.act('cmd_take(jazz)') == ('take[O=jazz]', 'done')
    assert j.act('cmd_take(rock)') == ('retake[O=rock]', 'done')
    assert j.beat_fired == ['retake[O=rock]', 'give_way[A=jazz]', 'take_over[O=rock]']
    st = j.domain.state
    assert st['active(rock)'] == 1 and st['on'] == 1 and not st['active(jazz)']
    assert not any(a.startswith(('changing', 'between', 'next_on(')) for a in st)       # nothing left in the middle


def test_what_is_not_there_is_not_taken_away_and_nothing_sent_is_not_shown():
    assert 'not there' in wrong({'say': 'x', 'world': ['-light_lit(l1)']})
    assert 'nothing was sent' in wrong({'say': 'x', 'shown': 'true'})


def test_only_a_reading_makes_it_known():
    for shown, going in (('true', {'lighting': '1'}), ('false', {})):
        assert wrong(ON, {'say': 'reading', 'shown': shown, 'going': going}) == ''
    assert 'going' in wrong(ON, {'say': 'reading', 'shown': 'false', 'going': {'lighting': '1'}})


def test_a_port_with_its_verbs_crossed_is_found(monkeypatch):
    real = ports.read

    def crossed(folder):
        d = real(folder)
        d['offers']['ON'], d['offers']['OFF'] = d['offers']['OFF'], d['offers']['ON']
        return d
    monkeypatch.setattr(ports, 'read', crossed)
    assert 'going' in wrong(ON, {'say': 'reading', 'shown': 'true', 'going': {'lighting': '1'}})


def test_a_program_that_does_not_answer_is_a_failure_and_not_silence(monkeypatch):
    monkeypatch.setattr(joint, 'METISC', '/bin/false')
    assert 'FAILED' in wrong({**ON, 'answer': 'none', 'rule': 'none', 'ends': 'none'})


# A slot whose values are a closed set is an enum, so her voice sees the choices and fills them on the first call
# (nina-controller, 2026-12-13; ontology/slots.py): every intent.yaml of the catalog, its plugins and the office copy.
@pytest.mark.parametrize('path', slots.intents(os.path.join(HERE, '..')), ids=lambda p: os.path.relpath(p, os.path.join(HERE, '..')))
def test_a_closed_slot_is_an_enum(path):
    assert slots.check(path) == {}


SCOPE = {'slots': {'scope': 'string', 'calendar': 'string'}, 'guidance':
         '`calendar` is "nina" unless the person names another. `scope` is only for an event that repeats, and only as '
         'the person says it: "one" (just this one occurrence: its day in `due`) or "all" (every occurrence); when they '
         'have not said, leave it out and the rules ask "just this one, or all of them?".'}


# CONTROL: the check finds a closed set left a string (quoted words; a bare list; a list whose explanations are in
# parentheses), and not one declared an enum, nor an open set (the person's own words, another one named).
@pytest.mark.parametrize('slot, slot_type, guidance, found', [
    ('scope', 'string', SCOPE['guidance'], ['one', 'all']),
    ('scope', {'enum': ['one', 'all']}, SCOPE['guidance'], None),
    ('calendar', 'string', SCOPE['guidance'], None),
    ('mood', 'string', '`mood` is one of calm, wake, sleep (gentle: calm).', ['calm', 'wake', 'sleep']),
    ('mood', 'string', '`mood` is ONE of: named (who it is: `value` is the name, as they said it), away (or "away").',
     ['named', 'away']),
    ('kind', 'string', '`kind` keeps only that kind ("the lights": light): light, fan, water_heater.', ['light', 'fan', 'water_heater']),
    ('colour', 'string', '`colour` is one of warm, cool, or what the person said.', None),
    ('words', 'string', '`words` is the person\'s words ("something calm", "that station").', None),
])
def test_the_closed_slot_check_finds_what_it_should(slot, slot_type, guidance, found):
    assert slots.closed({'slots': {slot: slot_type}, 'guidance': guidance}) == ({slot: found} if found else {})


# A rule that asks the person for a slot is declared in its card's asks: {rule: slot} (nina-controller, 2026-12-13: her
# host tells her voice to call again with it, from the rule and never from the sentence): each a rule of the domain,
# each slot one of the card's.
@pytest.mark.parametrize('path', [p for p in slots.intents(os.path.join(HERE, '..'))
                                  if (slots.yaml.safe_load(open(p)) or {}).get('asks')],
                         ids=lambda p: os.path.relpath(p, os.path.join(HERE, '..')))
def test_a_rule_that_asks_names_a_slot_of_its_card(path):
    assert slots.check_asks(path) == []


# CONTROL: a rule not in the domain, and a slot not of the card, are found; the right ones are not.
@pytest.mark.parametrize('asks, found', [
    ({'left_repeating': 'scope'}, []),
    ({'left_repeated': 'scope'}, ['left_repeated: no such rule in the domain']),
    ({'left_repeating': 'which'}, ['left_repeating asks for which: not a slot of the card']),
])
def test_the_asks_check_finds_what_it_should(asks, found):
    assert slots.asks_wrong({'slots': {'scope': {'enum': ['one', 'all']}, 'due': 'string'}, 'asks': asks},
                            {'left_repeating', 'left_unclear'}) == found


def test_the_rules_of_a_domain_are_read():
    assert {'left_repeating', 'left_unclear', 'left_theirs'} <= slots.rules(os.path.join(DEVICES, 'agenda'))


def test_a_verb_over_kinds_asks_the_class_of_what_it_calls():
    """The devices card's verbs are over kinds (ON begins lighting on a lamp, dehumidifying on a dehumidifier): its
    joint steps say the class of the device called, and the port's kinds give the deed (OPEN on a gate is open door,
    on an awning end shading). CONTROL: a step that says no class, or one the verb does not reach, is a failure,
    never asked as asked(begin,None)."""
    card = os.path.join(DEVICES, 'devices')
    steps = copy.deepcopy(ports.words(os.path.join(card, 'joint.yaml'))['steps'][:2])
    out, _ = joint.run(card, steps)
    assert [w for _, w in out] == [[], []], out
    for cls, says in ((None, 'the step says the class of what it calls'), ('guarding', 'the step says the class')):
        bad = copy.deepcopy(steps)
        bad[1].pop('class')
        if cls:
            bad[1]['class'] = cls
        out, _ = joint.run(card, bad)
        assert out[1][1] and out[1][1][0].startswith('FAILED: ON is a verb over kinds') and says in out[1][1][0], out
