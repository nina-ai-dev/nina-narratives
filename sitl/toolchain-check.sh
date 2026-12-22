#!/usr/bin/env bash
# toolchain-check.sh: the SITL runs Nina's own toolchain, the one her release ships (the user, 2026-12-19: "Init
# toolchain should be the same as release. I mean as latest, which used by Nina"). Compared with nina-live main:
#
#   metisc          this catalog's PIN_METIS_LANG (.github/workflows/catalog.yml)  = nina-live release.yml's PIN_METIS_LANG
#   semantic world  sitl/semworld-step/go.mod's metis-worlds semantic-world       = nina-live go.mod's
#   home            sitl/semworld-step/go.mod's nina-home (her home, since nina-split step 8) = nina-live go.mod's
#
# Exit 1 on a difference, saying which and what nina-live has: move the pin here (sitl/pinned.sh rebuilds metisc
# when its pin moves; `go get` the semantic world in sitl/semworld-step). NINA_LIVE: a nina-live checkout to read
# instead of GitHub's main.
#
# Not compared (said, not hidden): the rule engine. Nina runs her rules on metis-runtime (Go); the SITL runs them on
# metispy and metis-agent (Python, the reference implementation), pinned in catalog.yml.
set -uo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
live() {   # a file of nina-live main
  if [ -n "${NINA_LIVE:-}" ]; then cat "$NINA_LIVE/$1"
  else curl -fsSL "https://raw.githubusercontent.com/nina-ai-dev/nina-live/main/$1"; fi
}
pin() { sed -n "s/^ *$1: *\([0-9a-f]\{40\}\).*/\1/p" | head -1; }
world() { sed -n 's#.*metis-worlds/libs/semantic-world/go v[^ ]*-\([0-9a-f]\{12\}\).*#\1#p' | head -1; }
home() { sed -n 's#.*nina-ai-dev/nina-home v[^ ]*-\([0-9a-f]\{12\}\).*#\1#p' | head -1; }

ours_lang=$(pin PIN_METIS_LANG < "$ROOT/.github/workflows/catalog.yml")
ours_world=$(world < "$ROOT/sitl/semworld-step/go.mod")
ours_home=$(home < "$ROOT/sitl/semworld-step/go.mod")
hers_lang=$(live .github/workflows/release.yml | pin PIN_METIS_LANG) || { echo "toolchain-check: nina-live's release.yml not read" >&2; exit 2; }
hers_world=$(live go.mod | world) || { echo "toolchain-check: nina-live's go.mod not read" >&2; exit 2; }
hers_home=$(live go.mod | home) || { echo "toolchain-check: nina-live's go.mod not read" >&2; exit 2; }
[ -n "$hers_lang" ] && [ -n "$hers_world" ] && [ -n "$hers_home" ] || { echo "toolchain-check: nina-live's pins not found" >&2; exit 2; }

fail=0
if [ "$ours_lang" = "$hers_lang" ]; then echo "metisc          ${ours_lang:0:12}  same as Nina's release"
else echo "metisc          SITL ${ours_lang:0:12}, Nina's release ${hers_lang:0:12}: move PIN_METIS_LANG"; fail=1; fi
if [ "$ours_world" = "$hers_world" ]; then echo "semantic world  $ours_world  same as Nina's"
else echo "semantic world  SITL $ours_world, Nina's $hers_world: go get .../semantic-world/go@$hers_world in sitl/semworld-step"; fail=1; fi
if [ "$ours_home" = "$hers_home" ]; then echo "home            $ours_home  same as Nina's"
else echo "home            SITL ${ours_home:-none}, Nina's $hers_home: go get github.com/nina-ai-dev/nina-home@$hers_home in sitl/semworld-step"; fail=1; fi
exit $fail
