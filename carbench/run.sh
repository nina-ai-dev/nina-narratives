#!/usr/bin/env bash
# carbench: level 1 of the car's tests, no LLM and no car: her rules in the car's composition, on their own.
# (The levels: ivx-docs design/IVX-VAL/IVX_Test_Pyramid_and_Deployment_v0.2.md; the maintainer, 2026-12-31.)
#
#   1. the car's field held to the signal set, her readings of it, and who may say yes (ontology/test_car_*.py)
#   2. every deed of the car's things, asked of the rules by every role (carbench/deeds.py, recorded in deeds.yaml)
#   3. every plugin's rules on the car's director (carbench/plugins.py): the packages beside this checkout, or CAR_PLUGINS
#   4. every scene of the stories, three seeds each (sitl/scene.py; workspaces/car/scenarios)
#
# STRICT=1: a scene whose plugin is not here fails too (the private plugins' scenes: the maintainer's machines).
# The trials of the car's units run with the ontology's (ontology/pysim.py); the car's image with the images.
#   METISC, METIS_PY: as sitl/certify.sh. Exit 0: all of it passed.
set -uo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
PKG=${PKG:-$ROOT/../perotheia-packages}
export METISC=${METISC:-$PKG/metis-lang/src/metisc} METIS_PY=${METIS_PY:-$PKG/metis-agent/py/.venv/bin/python}
fail=0
"$METIS_PY" -m pytest -q ontology/test_car_*.py || fail=1
"$METIS_PY" carbench/deeds.py || fail=1
"$METIS_PY" carbench/plugins.py || fail=1
scenes=$(find workspaces/car/scenarios -name '*.yaml' | sort)
[ -n "$scenes" ] || { echo "no scene found"; fail=1; }
"$METIS_PY" sitl/scene.py ${STRICT:+--strict} $scenes || fail=1
[ $fail = 0 ] && echo "carbench: passed" || echo "carbench: FAILED"
exit $fail
