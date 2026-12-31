"""A certificate joined of parts is one only when nothing is missing (sitl/certificate.py)."""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from certificate import join  # noqa: E402

PIECES = ['images', 'generated:own', 'tests:a.py']


def part(*ran, **more):
    return {'certified': True, 'ran': list(ran), 'catalog': 'abc', 'images': [], 'scenarios': {'same': 1}, 'tests': ['1 passed'], 'metisc': 'x', **more}


WHOLE = [part('images', 'generated:own'), part('scenarios:1/2'), part('scenarios:2/2'), part('tests:a.py')]


def test_the_whole_is_certified():
    cert, wrong = join(WHOLE, PIECES)
    assert cert['certified'] and not wrong and cert['scenarios'] == {'same': 4} and cert['tests'] == ['1 passed']


def test_a_hole_a_red_or_another_revision_is_not():
    for i in range(len(WHOLE)):
        assert not join(WHOLE[:i] + WHOLE[i + 1:], PIECES)[0]['certified'], WHOLE[i]['ran']
        for bad in ({'certified': False}, {'catalog': 'other'}):
            some = copy.deepcopy(WHOLE)
            some[i].update(bad)
            assert not join(some, PIECES)[0]['certified'], (WHOLE[i]['ran'], bad)
    assert not join([], PIECES)[0]['certified']
