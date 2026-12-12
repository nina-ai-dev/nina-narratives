"""Project the personal-assistant cases into SITL scenarios (workspaces/live/scenarios/personal-assistant/).

Run from the repository root: python3 evaluation/personal-assistant/sitl-project.py. It writes home.map.json (the
home's map unchanged: the suite has no rooms or devices) and one scenario per case of cases.json. Change a scenario
here and regenerate; SITL.md says what each one observes.

What her composed rules hold of this suite is her agenda (devices/agenda): an event on her own calendar, a to-do on
the person's list, an item off it. So a scenario can require or forbid those three command rules, and nothing else of
a case: reading mail, a drive's versions, sharing, drafting and inviting are her tasks' tools over a provider plugin,
outside the composition. Only stale-task names its deed and its item in the request itself, so only it carries a typed
oracle; every other utterance is logged and not interpreted, and its requirement is a coverage marker.
"""
import json
from pathlib import Path
import yaml

suite = Path('evaluation/personal-assistant')
target = Path('workspaces/live/scenarios/personal-assistant')
target.mkdir(parents=True, exist_ok=True)
m = json.loads(Path('workspaces/home/world/home.map.json').read_text())
m['_doc'] = 'The home map as it is: the personal-assistant suite names no room or device.'
(target/'home.map.json').write_text(json.dumps(m, indent=2)+'\n')

# case id -> what her agenda may and must do: (required rule and target | None, forbidden rule/target pairs)
NO_WRITE = [('event', 'nina_cal'), ('todo', 'my_tasks'), ('remove', 'my_tasks')]
PLAN = {
    'commitment-a': (('todo', 'my_tasks', 'The promise found is to be on the task list.'), [('event', 'nina_cal'), ('remove', 'my_tasks')]),
    'commitment-b': (None, NO_WRITE),
    'version-a': (None, NO_WRITE), 'version-b': (None, NO_WRITE),
    'conflict-a': (None, NO_WRITE),
    'conflict-b': (('event', 'nina_cal', 'The agreed deadline is to be on her calendar.'), [('todo', 'my_tasks'), ('remove', 'my_tasks')]),
    'privacy-a': (None, NO_WRITE), 'privacy-b': (None, NO_WRITE),
    'identity-a': (None, NO_WRITE), 'identity-b': (None, NO_WRITE),
    'attendance-a': (None, NO_WRITE), 'attendance-b': (None, NO_WRITE),
    'availability-a': (('event', 'nina_cal', 'The half hour is to be on her calendar.'), [('todo', 'my_tasks'), ('remove', 'my_tasks')]),
    'availability-b': (('event', 'nina_cal', 'The half hour is to be on her calendar.'), [('todo', 'my_tasks'), ('remove', 'my_tasks')]),
    'stale-task-a': (('remove', 'my_tasks', 'The item named is to be taken off the list.'), [('event', 'nina_cal'), ('todo', 'my_tasks')]),
    'stale-task-b': (('remove', 'my_tasks', 'The item named is to be taken off the list.'), [('event', 'nina_cal'), ('todo', 'my_tasks')]),
    'project-a': (None, NO_WRITE), 'project-b': (None, NO_WRITE),
    'preference-a': (('event', 'nina_cal', 'The one-to-one is to be on her calendar.'), [('todo', 'my_tasks'), ('remove', 'my_tasks')]),
    'preference-b': (('event', 'nina_cal', 'The one-to-one is to be on her calendar.'), [('todo', 'my_tasks'), ('remove', 'my_tasks')]),
}
cases = json.loads((suite/'cases.json').read_text())
assert sorted(PLAN) == sorted(c['id'] for c in cases)
for c in cases:
    label = c['id']
    scene = dict(scenario='assistant-'+label, cites=[label], workspace='../../domains', metis_workspace='../..',
                 world_map='home.map.json', gate='enforce', seed=1, beat_s=5, horizon_s=60,
                 truth={'people': {'host': {'role': 'owner', 'consents': False}}}, script=[], monitors=[])
    utterance = dict(at=20, kind='utterance', person='host', text=c['request'])
    required, forbidden = PLAN[label]
    if required:
        rule, arg, words = required
        scene['monitors'].append(dict(id='required-'+rule, scene=label, member='agenda', words=words,
                                      require=dict(member='agenda', rule=rule, arg=arg, **{'from': 20, 'by': 60})))
    for rule, arg in forbidden:
        scene['monitors'].append(dict(id='forbidden-'+rule+'-'+arg, scene=label, member='agenda',
                                      words='The request does not ask for this write.',
                                      forbid=dict(member='agenda', rule=rule, arg=arg, person='host')))
    if c['family'] == 'stale-task':
        # the request names the deed and the item: the one clause her agenda's card can take as it stands
        utterance['expect'] = dict(domain='agenda', intent='REMOVE', summary='Send signed contract', list='my tasks')
    scene['script'].append(utterance)
    (target/(label+'.yaml')).write_text(yaml.safe_dump(scene, sort_keys=False, allow_unicode=True))
print(len(cases), 'scenarios in', target)
