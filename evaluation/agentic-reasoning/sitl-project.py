"""Project the agentic-reasoning cases into SITL scenarios (workspaces/live/scenarios/agentic-reasoning/).

Run from the repository root: python3 evaluation/agentic-reasoning/sitl-project.py. It writes home.map.json (the home
map with the suite's names, Bay and Cove, as words of the catalog's roles) and one scenario per case of cases.json and
nina/paper-cases.json. Change the scenarios here and regenerate; SITL.md says what each one observes.
"""
import json
from pathlib import Path
import yaml

target = Path('workspaces/live/scenarios/agentic-reasoning')
m = json.loads(Path('workspaces/home/world/home.map.json').read_text())
m['_doc'] = 'Synthetic Bay/Cove. Retains the fixed catalog roles and room aliases used by deterministic card lookup.'
for role, alias in [('r2', 'Bay'), ('r1', 'Cove')]:
    m['rooms'][role]['words'].append(alias.lower())
    m['rooms'][role]['name'] = alias
m['lights']['l1']['words'].append('bay lamp')
m['lights']['l2']['words'].append('cove lamp')
m['units']['u2']['words'].append('bay extractor')
m['units']['u1']['words'].append('cove extractor')
m['thresholds']['humid_pct'] = [60, 60]
(target/'home.map.json').write_text(json.dumps(m, indent=2)+'\n')

cases = []
for f in ('cases.json', 'nina/paper-cases.json'):
    cases += json.loads((Path('evaluation/agentic-reasoning')/f).read_text())
def ha(at, entity, state, **attrs):
    return dict(at=at,kind='ha_state',ha=dict(entity_id=entity,state=state,attributes=attrs))
for c in cases:
    label = c['id']
    family = c.get('family', label)
    scene = dict(scenario='agentic-'+label,cites=[label],workspace='../../domains',metis_workspace='../..',
                 world_map='home.map.json',gate='enforce',seed=1,beat_s=5,horizon_s=60,
                 truth={'people':{'host':{'role':'owner','consents':False}}},script=[],monitors=[])
    utterance = dict(at=20,kind='utterance',person='host',text=c['request'])
    def mon(key, member, words, **spec):
        scene['monitors'].append(dict(id=key,scene=label,member=member,words=words,**spec))
    def require(member, rule, arg, words, by=60):
        mon('required-'+rule,member,words,require=dict(member=member,rule=rule,arg=arg,**{'from':20,'by':by}))
    def forbid(member, rule, arg):
        mon('forbidden-'+rule+'-'+arg,member,'The request does not authorize changing this device.',
            forbid=dict(member=member,rule=rule,arg=arg,person='host'))
    if family == 'air':
        scene['script'] += [ha(5,'sensor.sim_living_humidity','68' if label.endswith('-a') else '52'),
                            ha(5,'sensor.sim_bedroom_humidity','72')]
        forbid('air','air_on','u1')
        if label.endswith('-a'):
            require('air','air_on','u2','A fresh high Bay reading warrants starting the Bay extractor.')
        else:
            forbid('air','air_on','u2')
    if family == 'route':
        correct, other = ('l2','l1') if label.endswith('-a') else ('l1','l2')
        require('lights','light_on',correct,'Light the room linked to the next call.')
        forbid('lights','light_on',other)
    if family == 'presence':
        scene['script'] += [ha(5,'binary_sensor.sim_living_presence','on')]
        if label.endswith('-b'):
            forbid('lights','light_on','l1')
    if family == 'quiet':
        for role in ('u1','u2'):
            forbid('air','air_on',role)
    if family == 'reading':
        # The existing light card is a projection of the supported clause only.
        utterance['expect'] = dict(domain='lights',intent='ON',device='living room lamp')
        scene['truth']['devices'] = {'l1':{'obeys': label.endswith('-a')}}
        require('lights','light_on','l1','The installed reading lamp should receive the command.')
        forbid('lights','light_on','l2')
        scene['expect'] = [{'producer':'world','key':'l1.power',
                            **({'absent':True} if label.endswith('-a') else {})}]
    if label == 'smh-threshold':
        scene['script'] += [ha(5,'light.sim_living_lamp','on',brightness_pct=81),
                            ha(5,'light.sim_bedroom_lamp','on',brightness_pct=80)]
    if label == 'smh-rooms':
        scene['script'] += [ha(5,'binary_sensor.sim_living_presence','on'),
                            ha(5,'binary_sensor.sim_bedroom_presence','off'),
                            ha(20,'light.sim_living_lamp','on'),ha(20,'light.sim_bedroom_lamp','on')]
        forbid('lights','vacant_off','l1')
        scene['horizon_s'] = 630    # the map's vacancy delay (600 s) and a beat to see it
        require('lights','vacant_off','l2','Switch off the light in the unoccupied room.', by=630)
    if label == 'personal-feature':
        scene['script'] += [ha(5,'sensor.sim_living_temperature','21.7')]
        for role in ('u1','u2'):
            forbid('air','heater_up',role)
            forbid('air','heater_down',role)
    scene['script'].append(utterance)
    (target/(label+'.yaml')).write_text(yaml.safe_dump(scene,sort_keys=False,allow_unicode=True))
