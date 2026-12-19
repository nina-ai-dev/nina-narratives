#!/usr/bin/env bash
# pinned.sh: the certified toolchain on a developer's machine, as CI builds it (.github/workflows/catalog.yml):
# each Metis repository at its PIN_* revision, metisc built (OCaml, stdlib only), metis-agent's Python in a venv
# without model libraries. A local checkout beside this repository (../perotheia-packages/<repo>) is cloned with
# --shared, so nothing is fetched and the checkout itself is never touched; otherwise the repository is cloned from
# GitHub. Idempotent: a repository already at its pin is left as it is.
#
#   sitl/pinned.sh                  # build or refresh $PINNED (default ~/.cache/nina-sitl/pinned)
#   source "$PINNED/env.sh"         # METISC, METIS_PY, PKG for sitl/run.sh, sitl/regress.py, sitl/certify.sh
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PINNED=${PINNED:-$HOME/.cache/nina-sitl/pinned}
LOCAL=${LOCAL_PKG:-$ROOT/../perotheia-packages}
WF="$ROOT/.github/workflows/catalog.yml"
pin() { sed -n "s/^ *PIN_$1: *\([0-9a-f]*\).*/\1/p" "$WF"; }
mkdir -p "$PINNED/perotheia-packages"
for spec in METIS_LANG:metis-lang METISPY:metispy METIS_CATALOG:metis-catalog METIS_LOOP:metis-loop \
            METIS_WORLDS:metis-worlds METIS_AGENT:metis-agent; do
  key=${spec%%:*}; repo=${spec#*:}; rev=$(pin "$key")
  [ -n "$rev" ] || { echo "pinned.sh: no PIN_$key in $WF" >&2; exit 1; }
  dst="$PINNED/perotheia-packages/$repo"
  if [ ! -d "$dst/.git" ]; then
    if [ -d "$LOCAL/$repo/.git" ]; then git clone -q --shared --no-checkout "$LOCAL/$repo" "$dst"
    else git clone -q --no-checkout "https://github.com/metis-lang-dev/$repo" "$dst"; fi
  fi
  git -C "$dst" cat-file -e "$rev^{commit}" 2>/dev/null || git -C "$dst" fetch -q origin "$rev"
  git -C "$dst" checkout -q --detach "$rev"          # also writes the tree of a fresh --no-checkout clone
  echo "$repo $(git -C "$dst" rev-parse --short HEAD)"
done
P="$PINNED/perotheia-packages"
# metisc is rebuilt when its pin moved: a binary from an older pin parses an older language (2026-12-19: a 12-02
# metisc kept under the 12-16 pin failed every live scenario with "parse error: 21:12: expected '{'")
rev=$(git -C "$P/metis-lang" rev-parse HEAD)
if [ ! -x "$P/metis-lang/src/metisc" ] || [ "$(cat "$P/metis-lang/src/.metisc-rev" 2>/dev/null)" != "$rev" ]; then
  make -s -C "$P/metis-lang/src" metisc && echo "$rev" > "$P/metis-lang/src/.metisc-rev"
fi
if [ ! -x "$PINNED/venv/bin/python" ]; then
  python3 -m venv "$PINNED/venv"
  "$PINNED/venv/bin/pip" install -q PyYAML==6.0.3 pytest==9.1.1 numpy==2.5.4 aiohttp==3.14.5
  for p in metispy metis-catalog metis-loop/sdk metis-worlds/libs/semantic-world metis-agent/py; do
    "$PINNED/venv/bin/pip" install -q --no-deps -e "$P/$p"
  done
fi
cat > "$PINNED/env.sh" <<EOF
export PKG="$P"
export METISC="$P/metis-lang/src/metisc"
export METIS_PY="$PINNED/venv/bin/python"
EOF
echo "pinned toolchain ready: source $PINNED/env.sh"
