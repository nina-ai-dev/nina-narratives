#!/usr/bin/env bash
# The six catalog goals of design/imagine/PLAN-TASK.md, each with a control, through `plan` in the metis shell.
# METIS: the shell with the plan verb (default: metis's worktree wrapper). Output: RESULTS.txt beside this.
cd "$(dirname "$0")"
M=${METIS:-$HOME/repo/redesign/plan/metis}
case_() { # title, world, commands...
  local t=$1 w=$2; shift 2
  echo "=================================================================="
  echo "## $t"
  printf '   %s\n' "$@"
  local s=$(date +%s.%N)
  printf '%s\n' "$@" "state" | timeout 600 "$M" "$w" 2>&1 \
    | grep -v "^warning\|^llm \|^workspace\|^type 'help'\|^metis shell\|^stage act\|^llp> [a-z_]*(.*):1$\|^llp> note:" \
    | sed -e 's/options: end airing, end cleaning.*add entry)/options: every deed she may do (31))/'
  echo "   (wall $(printf '%.2f' $(echo "$(date +%s.%N) - $s" | bc)) s, shell start included)"
}
S=../sandbox.llp; Q=proposed-airing-noise.llp
case_ "1 b01-c06-s01 dinner clock: a meal coming, food there, cooking not begun -> cooking first" $S \
  "assert coming(meal)" "assert have(food)" "plan made(cooking)" "plan made(meal)" "plan made(meal) with begin:cooking begin:meal"
case_ "1 control: the goal already so -> no step" $S \
  "assert made(cooking)" "plan made(cooking)"
case_ "1 control: food short -> the entry first" $S \
  "assert coming(meal)" "assert short(food)" "plan made(cooking)" "plan made(meal) with add:entry begin:cooking begin:meal"
case_ "2 b01-c06-s02 simplify or tell: NOT STATEABLE (no time, no simpler recipe, no telling a person); the alternatives the verb gives, on a goal that can be stated (two ways to a fair humidity)" $S \
  "assert level_is(humidity,here,high)" "assert level_is(humidity,outside,fair)" "plan level_is(humidity,here,fair) with begin:dehumidifying begin:airing"
case_ "2 control: one way only -> one plan, said so" $S \
  "assert level_is(humidity,here,high)" "assert level_is(humidity,outside,high)" "plan level_is(humidity,here,fair) with begin:dehumidifying begin:airing"
case_ "3 b01-c08-s03 restore settings: NOT STATEABLE (no settings, no unit that does not answer); asked anyway, no invented step" $S \
  "plan restored(settings)"
case_ "3 control: a goal the terms have, for the same unit's function (the air: freshness), is answered" $S \
  "assert level_is(freshness,here,low)" "assert level_is(freshness,outside,fair)" "plan level_is(freshness,here,fair) with begin:airing"
case_ "4 b01-c02-s03 quiet working scene: NOT PLANNABLE today (the row pushes(airing, noise, high) was refused: a fan's loudness depends on its speed, which the ontology has no word for)" $S \
  "assert at(airing,here)" "assert level_is(noise,here,high)" "plan level_is(noise,here,fair) with lower:airing end:airing without end:airing"
case_ "4 counterexample only (the refused row): with it, 'lower airing' is not even possible (easing has no lower airing), and 'end airing' would be" $Q \
  "assert at(airing,here)" "assert level_is(noise,here,high)" "plan level_is(noise,here,fair) with lower:airing end:airing"
case_ "4 control: music the cause, which lowering eases -> lower music" $S \
  "assert at(music,here)" "assert level_is(noise,here,high)" "plan level_is(noise,here,fair) with lower:music end:music without end:music"
case_ "5 v02-c08-s02 then Radu cannot come: NOT STATEABLE (no dates, no persons); impossible, no invented date" $S \
  "plan agreed(date)"
case_ "6 humid, cooking, rain outside -> dehumidifying, not airing" $S \
  "assert at(cooking,here)" "assert at(rain,outside)" "assert level_is(humidity,here,high)" "assert level_is(humidity,outside,high)" "plan level_is(humidity,here,fair)"
case_ "6 control: rain outside, only end cooking -> not reachable: the rain still pushes humidity" $S \
  "assert at(cooking,here)" "assert at(rain,outside)" "assert level_is(humidity,here,high)" "assert level_is(humidity,outside,high)" "plan level_is(humidity,here,fair) with end:cooking"
case_ "6 control: dry outside -> airing too" $S \
  "assert at(cooking,here)" "assert level_is(humidity,here,high)" "assert level_is(humidity,outside,fair)" "plan level_is(humidity,here,fair)"
