"""The home's edges scenes reads, one predicate home_edge(E) (the lifting audit's scenes batch): as the projection
gives them from the semantic world's state (project.py), and as a contract edge names an outside event (loop.py
edge_of). Two unrelated kinds: the household leaving and coming back (presence), and the sun rising (daylight)."""
from pathlib import Path

from loop import contracts, edge_of
from project import Projector

WORLD = Path(__file__).resolve().parent.parent / 'cognition' / 'interfaces' / 'world'
MAP = {'rooms': {'r1': {}}, 'lights': {}, 'units': {}, 'thresholds': {}}


def scenes_edges(p, **state):
    families, edges = p.project(state, 0)
    return p.for_member('scenes', families, edges)[1]


def test_the_home_emptying_and_the_dawn_are_scenes_home_edges():
    _, _, families = contracts(WORLD)
    p = Projector(MAP, families)
    assert scenes_edges(p, Presence={'r1': 'occupied'}, SunUp=False) == []
    assert scenes_edges(p, Presence={'r1': 'empty'}, SunUp=False) == ['home_edge(left_home)']
    assert scenes_edges(p, Presence={'r1': 'occupied'}, SunUp=True) == ['home_edge(came_home)', 'home_edge(dawn)']


def test_a_presence_event_is_the_contracts_home_edge():
    _, edges, _ = contracts(WORLD)
    assert edge_of({'kind': 'presence_edge', 'edge': 'left_home'}, edges, set())[0] == 'home_edge(left_home)'
    assert edge_of({'kind': 'presence_edge', 'edge': 'entered', 'id': 'r1'}, edges, set())[0] == 'entered(r1)'
