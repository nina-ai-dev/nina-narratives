#!/usr/bin/env bash
# The gate's answers the plan verb must keep (claudia, review 2; the user: her own lasting ideas need no yes, and
# where something speaks against one it becomes a suggestion). Exit 1 on any difference.
# METIS: the shell with the plan verb (default: metis's worktree wrapper).
cd "$(dirname "$0")/.."
M=${METIS:-$HOME/repo/redesign/plan/metis}
fail=0
check() { # title, expected line, commands...
  local t=$1 want=$2; shift 2
  if printf '%s\n' "$@" | timeout 600 "$M" sandbox.llp 2>&1 | grep -qF -- "$want"; then echo "  pass  $t"
  else echo "  FAIL  $t: no line '$want'"; fail=1; fi
}
check "her own begin cooking is propose" "1. begin cooking  — propose: she may do it herself" \
  "assert have(food)" "plan made(cooking)"
check "washing at night is suggest" "2. begin washing  — suggest: a person decides" \
  "assert short(cleaner)" "assert part(night)" "plan made(washing) with add:entry begin:washing"
check "control: washing by day is propose" "2. begin washing  — propose: she may do it herself" \
  "assert short(cleaner)" "assert part(day)" "plan made(washing) with add:entry begin:washing"
check "as owner, washing by day is held" "1. begin washing  — held: weighed, nothing speaks against it; it will be done" \
  "assert have(cleaner)" "assert part(day)" "plan made(washing) as owner"
check "as owner, washing at night is doubted" "1. begin washing  — doubted: something speaks against it; a person is asked" \
  "assert have(cleaner)" "assert part(night)" "plan made(washing) as owner"
exit $fail
