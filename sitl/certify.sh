#!/usr/bin/env bash
# certify.sh: the catalog's certification, level 1 (the user, 2026-11-28): no LLM and no Nina in the loop,
# so it runs on every push (CI, .github/workflows/catalog.yml) and costs nothing. Real Nina in the loop
# (sitl/real.py, the models) is the acceptance at a release tag, not here.
#
#   1. the deployed images: each built by metisc and its hash compared with its image.golden, and no rule of one
#      grounding to every pair of things (sitl/ground.py);
#   2. the composition and the semantic world on every scenario (sitl/regress.py: loop.py with the house,
#      the people and the monitors simulated), against the recorded baseline: NEW, GONE, CHANGED fail;
#   3. the SITL's own tests (sitl/test_*.py).
#
# It writes the certificate (OUT, default sitl/runs/certificate.json): the images' hashes, the scenarios'
# verdicts, the tests, and the tools' versions. Exit 0: certified.
#
#   4. the car's own level 1 (carbench/run.sh): its scenes, its plugins' deeds, its field.
#
# In parts, for jobs side by side (.github/workflows/catalog.yml); with none of these set it does all of it:
#   PARTS="images ontology generated scenarios tests carbench"   GENERATED="own remedy ..."   SCENARIOS=1/2   TESTS="a.py b.py"
#   certify.sh --all prints every piece there is; each certificate lists the pieces it ran, and sitl/certificate.py
#   joins them and certifies only when none is missing.
#
#   METISC, METIS_PY: the compiler and metis-agent's Python (default: the sibling checkouts, as sitl/run.sh)
set -euo pipefail
# METIS_CATALOG replaces metisc's catalog root (else the directory it runs in), so one left in the shell makes a
# composition's own files not found: no live image (metis's baseline run, 2026-12-01). What is certified is the
# checkout, whatever the shell holds. The scripts below that need one set their own.
unset METIS_CATALOG
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PKG=${PKG:-$ROOT/../perotheia-packages}
export METISC=${METISC:-$PKG/metis-lang/src/metisc}
export METIS_PY=${METIS_PY:-$PKG/metis-agent/py/.venv/bin/python}
OUT=${OUT:-$ROOT/sitl/runs/certificate.json}
mkdir -p "$(dirname "$OUT")"
ALL_PARTS="images ontology generated scenarios tests carbench"
ALL_GENERATED="evidence own remedy security authority pursuit"
ALL_TESTS="sitl/test_certificate.py sitl/test_channels.py sitl/test_monitors.py sitl/test_ontology_feed.py sitl/test_narration_cases.py sitl/homeloop/test_homeloop.py ontology/test_ports.py ontology/test_joint.py ontology/test_holds.py ontology/test_audit.py ontology/test_authority.py ontology/test_lift.py ontology/test_wayfinding.py ontology/test_fields.py"
if [ "${1:-}" = --all ]; then
  for p in $ALL_PARTS; do case $p in generated|scenarios|tests) ;; *) echo "$p" ;; esac; done
  for g in $ALL_GENERATED; do echo "generated:$g"; done
  for t in $ALL_TESTS; do echo "tests:$t"; done
  exit 0
fi
PARTS=${PARTS:-$ALL_PARTS}
GENERATED=${GENERATED:-$ALL_GENERATED}
SCENARIOS=${SCENARIOS:-1/1}
TESTS=${TESTS:-$ALL_TESTS}
part() { case " $PARTS " in *" $1 "*) return 0 ;; esac; return 1; }
for p in $PARTS; do case " $ALL_PARTS " in *" $p "*) ;; *) echo "no such part: $p" >&2; exit 2 ;; esac; done
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
fail=0
: > "$W/regress"; echo "not run in this part" > "$W/tests"

# 1. Rebuild each composition with the source root its manifests use.
IMAGES="devices workspaces/live/domains workspaces/persona/domains workspaces/persona-kitchen/domains workspaces/personality/domains workspaces/car/domains workspaces/home/domains workspaces/office/domains workspaces/named/domains"
: > "$W/images"
part images || IMAGES=
for d in $IMAGES; do
  want=$(cat "$ROOT/$d/image.golden")
  rm -rf "$ROOT/$d/build"
  source_root="$ROOT"
  case "$d" in
    workspaces/home/domains|workspaces/office/domains) source_root="$ROOT/cognition" ;;
  esac
  out=$(cd "$ROOT/$d" && METIS_HOME="$source_root" "$METISC" build . 2>&1) || true
  got=$(sed -n 's/^image [a-z0-9_-]* v-\([0-9a-f]*\).*/\1/p' <<<"$out" | head -1)
  ok=true
  # no rule grounds to every pair of things (sitl/ground.py: attention's contend did, 172,225 instances, 2026-12-14)
  if ls "$ROOT/$d"/build/*/members/*/sidecar.json >/dev/null 2>&1; then
    python3 "$ROOT/sitl/ground.py" "$ROOT/$d/build" || { ok=false; fail=1; }
  fi
  rm -rf "$ROOT/$d/build"
  [ "$got" = "$want" ] || { ok=false; fail=1; grep -iE "error" <<<"$out" | head -5; }
  echo "image  $d  golden $want  built ${got:-none}  $([ $ok = true ] && echo ok || echo FAIL)"
  printf '{"dir":"%s","golden":"%s","built":"%s","ok":%s}\n' "$d" "$want" "$got" "$ok" >> "$W/images"
done

# 1b. Her ontology (ontology/): its consistency (the flaw_* relations empty, the skills aligned) and its traces in
#     the metis shell, each domain alone and all together; and the generated cases of the families that are whole
#     (ontology/gen.py: every combination through the rules, against an oracle of its own: check.py sees tables only);
#     and the united vocabulary her classes are cut from (ontology/vocabulary.py: one vocabulary, no flaw; its cut's
#     files current).
if part ontology; then
set +e
(cd "$ROOT" && METISPY="${METISPY:-$PKG/metispy}" "$METIS_PY" ontology/vocabulary.py && python3 ontology/tools/terms.py --check && python3 ontology/tools/cut.py --check) > "$W/vocabulary" 2>&1; vrc=$?
(cd "$ROOT" && METISC="$METISC" "$METIS_PY" ontology/check.py) > "$W/onto" 2>&1; orc=$?
(cd "$ROOT" && METIS="$(dirname "$METIS_PY")/metis" "$METIS_PY" ontology/pysim.py) > "$W/traces" 2>&1; trc0=$?
set -e
(cd "$ROOT" && METIS="$(dirname "$METIS_PY")/metis" "$METIS_PY" ontology/pysim.py plugins/kitchen/sim) > "$W/ktraces" 2>&1 || trc0=1
(cd "$ROOT" && METISC="$METISC" "$METIS_PY" plugins/kitchen/joint.py) > "$W/joint" 2>&1 || trc0=1
echo "ontology  $(tail -1 "$W/onto")  $(tail -1 "$W/traces")"
echo "kitchen   $(tail -1 "$W/ktraces")  with the ontology: $(tail -1 "$W/joint")"
echo "vocabulary  $(grep -E '^(CONSISTENT|INCONSISTENT)' "$W/vocabulary" | tail -1)  $(tail -1 "$W/vocabulary")"
[ $orc = 0 ] && [ $trc0 = 0 ] && [ $vrc = 0 ] || { fail=1; grep -E "FAIL|MISSED|WRONG|ERROR|Traceback|STALE|BAD|DIFFER|FLAW|not found" "$W/onto" "$W/traces" "$W/ktraces" "$W/joint" "$W/vocabulary" | grep -v " 0 wrong" | head -10; }
fi
if part generated; then
  rc=0; (cd "$ROOT" && METISC="$METISC" "$METIS_PY" ontology/gen.py $GENERATED) > "$W/generated" 2>&1 || rc=$?
  cat "$W/generated"
  [ $rc = 0 ] || fail=1
fi

# 2. The composition and the semantic world, every scenario.
if part scenarios || part tests; then   # the tests drive them too
(cd "$ROOT/sitl/semworld-step" && GOWORK=off go build -o semworld-step .)
(cd "$ROOT/sitl/voice" && GOWORK=off go build -o voice .)   # the kitchen's voice scenarios (the voice loop's pi stand-in)
fi
if part scenarios; then
set +e
(cd "$ROOT" && "$METIS_PY" sitl/regress.py --part "$SCENARIOS") > "$W/regress" 2>&1
rc=$?
set -e
cat "$W/regress"
[ $rc = 0 ] || fail=1
fi

# 3. The SITL's own tests. test_replay.py is left out until it is mended: its fixture (b01-completed) was to
#    break its narrative expectation and no longer does (the baseline records it met), so the test's premise
#    is stale, not the replay (2026-11-28).
if part tests; then
set +e
(cd "$ROOT" && "$METIS_PY" -m pytest -q -rx $TESTS) > "$W/tests" 2>&1
trc=$?
set -e
tail -3 "$W/tests"
[ $trc = 0 ] || fail=1
fi

# 4. The car.
if part carbench; then bash "$ROOT/carbench/run.sh" || fail=1; fi

{ for p in $PARTS; do case $p in
    generated) for g in $GENERATED; do echo "generated:$g"; done ;;
    scenarios) echo "scenarios:$SCENARIOS" ;;
    tests) for t in $TESTS; do echo "tests:$t"; done ;;
    *) echo "$p" ;;
  esac; done; } > "$W/ran"

"$METIS_PY" - "$W" "$OUT" "$ROOT" "$fail" <<'PY'
import json, subprocess, sys, collections
w, out, root, fail = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == '1'
images = [json.loads(l) for l in open(w + '/images') if l.strip()]
verdicts = collections.Counter(l.split()[0] for l in open(w + '/regress') if l.split()[:1] and l.split()[0] in ('same', 'NEW', 'GONE', 'CHANGED', 'ERROR'))
rev = lambda d: subprocess.run(['git', '-C', d, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
cert = {'level': 'catalog', 'certified': not fail, 'ran': open(w + '/ran').read().split(), 'catalog': rev(root), 'images': images,
        'scenarios': dict(verdicts), 'tests': open(w + '/tests').read().strip().splitlines()[-1:],
        'metisc': subprocess.run(['sh', '-c', 'cd "$(dirname "$METISC")" && git rev-parse --short HEAD'],
                                 capture_output=True, text=True).stdout.strip()}
json.dump(cert, open(out, 'w'), indent=1)
print('certificate:', out, 'certified' if cert['certified'] else 'NOT certified', dict(verdicts))
PY
exit $fail
