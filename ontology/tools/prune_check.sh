#!/bin/sh
# The prune on her real director (metis-lang spec 21 §11; s-bc9a6dee ha-alignment slice 0a). In a worktree of HEAD:
#   as it is:  the live image's director key;
#   CONTROL:   a class under ported, under function, that no port reaches (prune_probe): the SAME director key;
#   CONVERSE:  the same, and a rows file that reaches it: a different key, and more events.
# METISC: the compiler (default: metisc on PATH). Exit 0 when all three hold.
set -eu
M=${METISC:-metisc}
ROOT=$(git rev-parse --show-toplevel)
T=$(mktemp -d)
trap 'git -C "$ROOT" worktree remove --force "$T/w" >/dev/null 2>&1; rm -rf "$T"' EXIT
git -C "$ROOT" worktree add -q --detach "$T/w" HEAD
# the worktree's plugin links are relative to the checkout: point them at the checkout's
for l in $(cd "$ROOT" && git ls-files -s | awk '$1 == "120000" {print $4}'); do
  ln -sfn "$(readlink -f "$ROOT/$l")" "$T/w/$l"
done
build() {
  rm -rf "$T/$1"
  ( cd "$T/w/workspaces/live/domains" && METIS_HOME="$T/w" "$M" build . -o "$T/$1" ) > "$T/$1.log" 2>&1 \
    || { echo "prune_check: $1: build failed"; cat "$T/$1.log"; exit 1; }
  awk '$1 == "member" && $2 == "director" {print $4}' "$T/$1/live.build"
}
# the director's size: its events when carried as events, its lines (rules and fact rows) when carried as rules
events() {
  d=$(echo "$T/$1"/live.image.*/members/director)
  if [ -f "$d/rules.wire" ]; then grep -vc '^#' "$d/rules.wire"; else grep -c '^E ' "$d/ground.wire"; fi
}
F="$T/w/ontology/classes/facts.llp"
# The probe: a class of no one's (never one of hers: a slice may make humidifying hers), under function, and under
# ported. ported is her source's when facts.llp declares it (slice 7: standing_open); else the base declares it,
# empty: a director carried as rules carries its types, so the CONTROL then differs from it only by the probe
P=prune_probe
grep -q '^type ported < class {' "$F" || printf 'type ported < class {}.\n' >> "$F"
k0=$(build base); e0=$(events base)
sed -i "s/^type ported < class {/type ported < class { $P/" "$F"
printf 'sub_class(%s, function).\n' "$P" >> "$F"
k1=$(build control); e1=$(events control)
mkdir -p "$T/reach"; printf 'W 2\nR is_a *ha_probe %s\n' "$P" > "$T/reach/port.rows"
sed -i "s|^given: {ported: \[ports\]}|given: {ported: [ports, $T/reach]}|" "$T/w/workspaces/live/domains/composition.yaml"
k2=$(build converse); e2=$(events converse)
echo "as it is  $k0 $e0 (events, or lines when carried as rules)"
echo "CONTROL   $k1 $e1"
echo "CONVERSE  $k2 $e2"
[ "$k0" = "$k1" ] && [ "$e0" = "$e1" ] || { echo "prune_check: CONTROL: a class no port reaches moved her director"; exit 1; }
[ "$k2" != "$k0" ] && [ "$e2" -gt "$e0" ] || { echo "prune_check: CONVERSE: a class a port reaches did not grow it"; exit 1; }
echo "prune_check: ok"
