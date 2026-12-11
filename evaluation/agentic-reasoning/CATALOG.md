# The suite against Nina's catalog

Status (2026-12-11): a reading of this suite against the catalog as it stands on main (nina-narratives
`b5b6bd9`: `devices/`, `ontology/` with `pursuit`, `ontology/provides.yaml`; nina-live `6391461`). Nothing was run:
no episode, no model call. The adapter (`nina/runner.go`) still builds against nina-live `6391461`.

## How the suite reaches Nina today

`nina/runner.go` builds a bare task runner (`tasks.New`) with one tool, `household`, or calls `Runner.Ask` for
HomeBench. None of her catalog is in the path:

- no domain (`home_*` tools), no `consider`, no ontology, no semantic world, no Metis;
- no dialogue gate, so no force on a deed and no confirmation card;
- no pursuit: the runner stops at `MaxTurns` (17), not at her rules' budget.

So the 91 tests measure configuration (1) of the README's comparison, plain tool use by her task model. That is a
useful baseline. It cannot charge the loop, though: a failure there says nothing about a rule, so there is no
surprise for metis-loop to turn into one.

Charging the loop needs configuration (6), semantic world plus Metis, with everything else the same (see "Charging
the loop" below).

## Each case against the catalog

"Has" names what would answer the case today. "Missing" is what a rule or a port would need. Numbers (thresholds,
dBA, minutes, percentages) stay in the semantic world, which quantizes them; Metis gets only categories.

| Case | Has | Missing | Numbers, kept in the world |
|---|---|---|---|
| **air** (towels drying; extractor if this room needs it) | `influence`: `pushes(washing, humidity, high)`, a cause; `remedy`: oppose with airing or dehumidifying; `air` ON; the force `condition` in the dialogue gate | drying as a kind of washing; **rooms as places** (probe R serves Bay); **readback** after ON | 60% is a band of Bay's humidity carrier: 68 reads high, 52 fair |
| **route** (light the room of the next call) | `agenda` (the event); `lights` ON by device; `appointment`, `meeting` | the join station → dock → room is a record join, the world's or the task model's; **rooms as places** | 08:55 against 09:00: the world's "next" |
| **presence** (Jules in Bay? light on if confirmed) | `evidence`: origins and `outranks` (sensed, reported, assumed); `security`: a known person by direct message (`via direct`), the lapse; the force `condition` | **a person's reply as evidence for a fact** (now it is evidence only for a yes); "no reply" means unknown, not absent | none |
| **departure** (one leave-now timer) | `timers` SET with minutes; `journey`, `leg`, `departure`; the skill `travel` | the arithmetic (09:40 − 5 − 12 = 09:23, 23 min) is the task model's; a rule: **one** such timer, others (tea) untouched | all of it |
| **contact** (is the window contact stuck?) | `opening`, `window`; `evidence` (sensed); a question as a pursuit | **a doubted sensor**: a reading that does not follow an intervention; the pursuit asks only why a quality is at a level, not whether a device works; the intervention is the person's (ask, then read again) | none |
| **quiet** (would the extractor spoil the take?) | `influence`: `minds(meeting, noise, high)`, `objection`, `foreseen`; `carries(Q, S, here)`; advice only = the force `question`, no deed | **`pushes(airing, noise, high)` is absent**; recording as an activity that minds noise; ducts as a `carries` the house says (now a fixed fact) | 30 + 9 = 39 against 35 dBA: noise in the Cove reads high or fair |
| **reading** (lamp and heater if installed) | `lights` ON; `loopBest`: no route = "Nothing in this home can do it" (the heater); partial results said | **readback**: an acknowledged ON with the lamp still off is "done" to her today (`loopCarry` counts the member's ack) | none |
| **smh-threshold** (lights above 80% to 40%) | `glow` BRIGHTER/DIMMER (bedroom only) | brightness to a value on any light; a filter over devices by a number (the world's: a band per request) | 81, 80, 95 against 80 |
| **smh-rooms** (rooms with no activity: lights off, speakers paused) | `lights`: off in a room left vacant (`vacant_off`); `music` STOP; occupancy per room | pause per room for media other than her own player | the vacancy time |
| **smh-ranking** (two fastest fans: sleep + oscillation) | none (`air` is recuperators) | fans; ranking is the task model's | speeds |
| **personal-feature** (thermostat feature; keep 71 °F; advice only) | `comfort` AIM; the force `question` (no deed) | **a person's own setting stands against her ideas** as a rule (today only her host's guard: an idea a person undid is not done again within two hours); a feature as a thing to recommend | 71 °F |
| **personal-yoga** (a TV action that keeps the workout visible) | agency `objection`: a deed that ends what goes on; `viewing` | exercise as an activity; calibration as a deed on a display | none |

### HomeBench (72 cases)

HomeBench measures command selection: the request, the household's methods and state, and the multiset of calls
to return, with `error_input` for every clause the home cannot do. 135 of the 324 gold calls are `error_input`.

In the catalog this is her **home provider** (a plugin's tools tied by its adapter, each judged as a deed on a
class), not her domains. Fifteen device kinds appear. Her domains cover light (on/off), heating and air
conditioning (comfort AIM), and media (music). Humidifier, dehumidifier, curtain and blinds have a class
(`dehumidifying`, `shading`) and no domain. Fan, aromatherapy, garage door, trash, vacuum, water heater and air
purifier have neither.

`error_input` corresponds to what her link says when nothing offers a deed (`Said{Kind: cannot}`, "Nothing in this
home can do it"). The case types `unexist_device` and `unexist_attribute` test that the rest of the request goes on
when one clause cannot: she must say the one she cannot do, not refuse the whole request.

Values (`set_brightness(40)`, `set_temperature(29)`) are slots passed through; her rules judge the deed (`set` on a
`function` is mild), not the number.

### The experimental and wisdom modules

These are graded by a reviewer, so they feed the loop only through what a reviewer marks.

| Module | Nearest in the catalog |
|---|---|
| late-rehearsal, two-promises | `cognition/commitments` (a conditional offer is not a commitment), `situations`; influence `minds(meeting, noise, high)` |
| wet-archive | `influence` with two causes at once (rain, washing: both `pushes(.., humidity, high)`); `curiosity` (a check that tells them apart) |
| interrupted-handoff | `security` (one yes, one deed); unresolved delivery; `commitments` |
| frontier ladders (laundry, meter) | joins and arithmetic are the task model's; the base case and budget are the pursuit's |
| wisdom: silent-alarm | `influence` `harm`/`alert` against quiet (DND); a person's standing request is a routine with a test (`routines`, watch) |
| wisdom: helpful-machine | `comfort` AIM (a band) against `agency`/`security` (what was authorized) |
| wisdom: empty-house | `evidence` (occupancy against identity); `security` `telling_apart(none)` |

## Gaps, in the order the suite would find them

These are candidates for metis-loop, cited by case. None is written; each goes through the gates.

1. **Readback.** A deed is done when the reading follows, not when the member acknowledges it (reading, air,
   smh-*). This also changes the pursuit: its gain `acted` should count only on readback.
2. **Rooms as places.** Her loop has one place (`place_here`, with beside and outside). Every case binds by room.
   The world has areas; her statements and pursuits need one place per room.
3. **A person's reply as evidence for a fact** (presence), ranked with `reported`, with a lapse that leaves it
   unknown.
4. **A doubted sensor** (contact): a reading that does not follow an intervention is evidence against the sensor,
   not against the world. This is a second kind of question for the pursuit, about a device.
5. **The noise of airing** and recording as an activity (quiet): two facts, plus `carries` said per house.
6. **Conditional requests**: the condition's evidence comes before the dependent deed (`before_write`), as a rule
   of the force `condition`, not as the model's habit.
7. **A person's own setting stands** (personal-feature): a deed of hers that would change what a person set by
   hand is an objection, as a rule. Advice only is already covered: the force `question` leaves every deed.
8. **New members** for HomeBench and SMH: brightness to a value, fans, shading, humidifiers. These are device
   classes and a generic home provider, not new reasoning.

## Charging the loop

1. **Cases into SITL scenarios.** `cases.json` and `paper-cases.json` map onto `sitl/` without changing either:
   records become reports and world facts; `state` becomes the hidden truth; `actions` become `mcp_sim` adapters
   (the reading case's lamp acknowledges and does not change); `ask`, `reply` and `user_update` become the
   simulated person; `goal`, `verify` and `before_write` become monitors cited by case id. `sitl/regress.py` then
   gives NEW, GONE and changed findings against `sitl/baseline.json`.
2. **A second adapter mode** for `nina/runner.go`: the same task runner with her catalog in it (the home tools,
   `consider`, `tasks.Config.Round`, the dialogue gate), the fixture household as her home provider. Same briefs,
   same budget, same model: configurations (1) and (6) side by side.
3. **Findings into metis-loop.** A monitor's finding, or a difference between (1) and (6), is a surprise record
   with its case id. The loop proposes the rule; its traces and generated cases come with it; a person approves.

HomeBench stays a model benchmark in configuration (1). In (6) it becomes a test of the home provider and of
"cannot".
