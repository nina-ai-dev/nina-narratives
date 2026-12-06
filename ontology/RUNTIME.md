# Feeding the ontology at runtime, and the scenarios that prove it

> **Historical document.** This preserves the original feed design and acceptance cases. The [current architecture](../README.md) supersedes its implementation status.

Design for nina-lead to implement (claudia, s-968cccb5, 2026-12-01). Today both directors include the ontology and
nothing feeds it: no rule of it fires in any scenario. This says what must reach it, from whom, in which beat, and
what is done with what it concludes. `plugins/kitchen/joint.py` plays the whole of it for one plugin in 150 lines of
Python and is the reference; where this text and that script differ, the script was run.

## 1. The feed

### 1.1 Who gives what

| Atom | Kind | Who gives it | From what exists today |
|---|---|---|---|
| `asked(deed, class)`, `asker(role)` | request, reading | the host, at the intent route (portlink `Ask`, metishome's gate) | the routed call's domain and verb, through `ontology/skills.yaml` or the plugin's `bridge.yaml` |
| `consented(deed, class)` | reading | the world contract, scoped to the act before it reaches the director | the contributors’ approval of the reviewed account and its audience (V02-C12-S5) |
| `check(class)` | edge | not fed yet: the host would ask it of each occurrence still going, at an occasion (a rest begun, the part of the day turned) | a light still on when somebody went to rest |
| `repeated(deed, class)` | edge | not fed yet: the habits' word that a person keeps asking this at a like moment | music asked for each morning |
| `lapsed(deed, class)` | reading | not fed yet: the world would say it in place of `consented` when a yes given for a time has run out | a kept routine's lasting step whose yes had a term |
| `revoked(deed, class)` | reading | not fed yet: the world would say it in place of `consented` when the person took the yes back | a contributor withdraws approval of the account |
| `noted(deed, class)` | edge | the host, when the deed HAPPENED: `Done(confirmed)`, or for a device `Confirmed` | a call's outcome says only that a command was sent; for a device the reading that confirms it is what happened (nina-lead, step 1: a unit that never starts must not be remembered as going on) |
| `became(quality, sphere, level)` | edge | the semantic world | a level port crossing a threshold (comfort's damp, chill and heat; presence) |
| `level_is(quality, sphere, level)` | reading | the semantic world | the same ports' current level; `outside` from the weather feed or an outdoor sensor |
| `wanted(quality, sphere, level)` | goal | the semantic world | what somebody set for a place (a setpoint: a room warm, the light no more than fair), as a level; the world keeps the degree, who set it and when. Not fed yet (ontology-alignment step 1: the world has no goal variable) |
| `at(class, sphere)` | reading | the semantic world | its register of what goes on (1.3) |
| `joined(class, class, sphere)` | edge | the semantic world | an occurrence begins where another goes on |
| `ahead(class, sphere)`, `coming(class)` | edge, reading | the semantic world | the calendar and the forecast, within a lead time |
| `part(daypart)` | reading | the semantic world | the clock (and the home's mode: night) |
| `short(class)` | edge | the host of the lists | an item asked for that is not there; a plugin's report |
| `differ(origin, origin)` | edge | the semantic world | its surprise "a reading against the belief", with the two origins |
| `over_for(class)` | edge | the host of the timers | a timer whose frame says what it is for, when it ends and that wait is still its occurrence's |

A place is never in an atom. The world gives `sphere` relative to the place the beat is about: `here` (that room),
`beside` (a room the map joins to it), `outside`. Which room, which device and which timer ride in the frame.

### 1.2 The world contract

One new contract, `interfaces/world/ontology.yaml`: owner `world`, consumer the director.
- `ports`: one for each quality (`humidity`, `temperature`, `light`, `noise`, `freshness`, `presence`), keyed by
  room, with the level names `low fair high` and thresholds in the map, not here. Where a port exists already under
  another name (comfort's `damp`), the contract reads the same world variable: one number, two quantisations.
- `edges`: `became`, `joined`, `ahead`, `differ`, each `from:` a world condition.
- `readings`: `level_is`, `at`, `part`, `coming`, given with the beat that needs them and taken back after it.
The projector (`sitl/project.py`, `for_member`) already turns a contract into a member's lines and edges; the
director becomes a member it serves. In deployment the same contract is nina-live's world host.

### 1.3 What goes on: the world's register

The world keeps one row for each occurrence: class, room, since when, from which origin. It is written by
- `noted(begin|end, class)` with the request's room in its frame (music, cooking, a timer);
- a device state that is a function running (a recuperator on: `airing` in its room);
- the weather feed (a phenomenon `outside`: rain, frost, sunshine, storm);
- the calendar (a meeting now; `coming` and `ahead` before it);
- a habit, as origin `assumed` (night: `rest` in the bedrooms), which any reading overrules.
`at` and `joined` are projections of it. This is the largest new piece, and it belongs to metis-worlds.

### 1.4 The beat

1. One question a beat: one `asked`, or one `became`, or one `joined`, `ahead`, `short`, `differ`, `over_for`.
   The host queues the rest. (`ontology/check.py` lists the atoms this protects: `at`, `became`, `going`, `level_is`.)
2. With the question go the readings about its place: `at(..)` for every row there, beside it and outside;
   `level_is(..)` for the quality asked about in the spheres that carry it; `part(..)`; `asker(..)`.
3. The director runs to quiescence. The host reads the conclusions (1.5) and takes everything back except
   `going(..)`, which is the ontology's own memory and must be in the director's snapshot.
4. A director that errors is a failure, not an answer: every act of that beat fails with `director_failed`.

### 1.4b One question to the composition's own director

Anything that decides uses the composition's own director, never a second copy of it (the user, 2026-12-01).
- Go: `DirectorLoop.Question(atoms, keep)` and `Tick.Question` (metis-agent branch `ontolink`). The atoms go in as
  world lines of one director beat that is no arrival; the trace rows give what was consumed and produced; what is
  left is returned and retracted in a second beat, except what `keep` names (`going(..)`). No effect of the beat is
  applied, so attention, the queue and the outcome are untouched. It runs through `Ops.Beat`, like any beat, so it
  is journaled (`tick-question`) and replayed as one. Tested with a fake `Ops`; NOT yet against a live tick.
- `pkg/ontolink` takes a `Director` with one method, `Question(atoms...)`. `MemberDirector` is the director of a
  built image on its own runtime (the tests); the tick's is a four-line adapter still to write.
- Python (`metis_agent.service.Live`, the SITL): the same shape is needed: world lines into the director's
  session, a beat, the trace's produce and consume, a retracting beat. `live.take` refuses the director today
  because it has no host; give it one whose only input is a question.

### 1.5 What is done with what it concludes

| Conclusion | The host |
|---|---|
| `go(deed, class)` | carries the request out |
| `held(..)` with `weigh(..)` left | the home carries it out after weighing consent and objections |
| `held(..)` with `doubt(..)` | asks for consent and gives the reason when `because(..)` is present. A person's yes is carried out without a second weighing. A plugin's or the model's request is declined |
| `turned_away(..)` | declines: not allowed |
| none of these | declines: the deed is not marked, or does not apply |
| `propose(deed, class)` | carries it out as hers: the one skill or plugin offering that deed on that class in the place of the beat; no second gate; `noted` when done; a refusal by the member's rules is final |
| `suggest(deed, class)` | asks a person to decide and gives the reason when `because(..)` is present |
| `cause`, `carried`, `foreseen`, `next_up`, `stands`, `overruled`, `unsure`, `wanted_for` | context for her voice and the log's `cause` column |
| a `why(..)` or `short(..)` with nothing concluded | the model's: it may propose, and the proposal comes back as `asked` by `service` |
Two equal proposals in one beat are one. A proposal for a deed already under way in that place is dropped.

**Fresh consent for lasting deeds** (the user, 2026-12-02). An explicit owner request supplies consent at home.
A current objection still requires fresh consent. An indirect proposal, Nina’s own idea or a request by another
role needs fresh consent when no check applies. Today the applicable checks cover beginning washing and beginning
cleaning. The office supplies `office_consent`. A lasting office deed requires a matching approval from the
world or a fresh yes. An applicable objection can still hold it. For V02-C12-S5 the world presents the approval
on the act’s beat. The publication contract matches the account and audience, and the gate carries
`consented(publish,record)` with that act into its queued question.

For an idea of her own, Nina may carry out an allowed mild deed or a lasting deed that clears the consent and objection checks.
A lasting idea that requires consent becomes `suggest` within the beat. The host sees the final verdict when
the director reaches quiescence.

**Humidity is the home's domain's** (the user, 2026-12-01). `left_to_domain(humidity)`: `became(humidity, ..)` raises
no `why`, so there is no idea, nothing for `Say` and no note for the model. The host still gives `became` and
`level_is`, filters nothing, and must never give `why(..)` itself: only the rules raise questions. What comfort says
goes to the voice as it does now. Two flaws keep it so: `flaw_left` (a question about it) and `flaw_minded`
(something minding it).

### 1.6 Roles

`owner`: the person at the voice (no speaker identification exists, so every voice request is the owner's; say so
in the log). `service`: background tasks and messages. `nina`: her own proposals. `guest` and `member` wait for
speaker identification. Tasks lose every deed but `add` under today's rows: decide per task before switching on.

### 1.7 Steps, each behind a switch that is off by default

1. `sitl/loop.py`: the director as a served member; the contract of 1.2 with only `part`, `asked`, `asker`,
   `noted` (the host's own atoms, no world change). Expect: the 37 baselines unchanged with the switch off; with it
   on, every routed request shows `go` or `held` in the trace and no command differs.
2. metis-worlds: the register (1.3) for `noted` and device states; `at`, `became`, `level_is` for humidity and
   temperature. Then `joined`; then weather and calendar (`outside`, `ahead`, `coming`); then `differ`.
3. Acting on `propose` and `suggest` (1.5), in the SITL first.
4. DONE (claudia): `pkg/ontolink` on metis-agent branch `ontolink`: the link in deeds and classes, on one
   director. `Ask`, `Confirm` (a person's yes to a doubted deed: that ticket only, for two minutes, for a role
   that may ask it), `Done` (`confirmed`, `sent`, anything else), `Confirmed`, `Tell`, `WaitOver`, `NextSlot`.
   Tables and marks come from the director's image; bridges are `bridge.yaml` and `skills.yaml`. 14 tests.
   `pkg/portlink` stays until the gate has moved; what each of its tests checks is mapped in the handback.
5. metishome's gate calls `Ask` and `Done`.

## 2. The scenarios

A scenario proves the ontology only if a rule of it fires and the trace shows why. Each of these needs its
counterpart where it must stay silent. Home incarnation, the test apartment's rooms.

| Scenario | Script | Expect (fired rule, then act) | Counterpart: nothing |
|---|---|---|---|
| onto-01 humid from cooking, dry day | cooking begins in the kitchen; humidity there goes high; outside low | `local`, `by_opposing`, `by_drawing`; she proposes airing and dehumidifying; one command | the same with nothing going on: `why` left, no command |
| onto-02 the same in rain | as 01, outside high, rain | `far`, `through`; dehumidifying only | humidity high in a room beside the kitchen: no cause |
| onto-03 frost | bedroom temperature low, frost outside | `far`, `by_opposing`: heating | bedroom warm, frost outside: `why` left |
| onto-04 forecast against sensor | forecast warm, outdoor sensor cold | `overrule_back`: the sensor stands, a surprise record | they agree: nothing |
| onto-05 rest and music beside | night mode, music begins in the room beside a bedroom | `clash_far`, `by_easing`: lower the music | music two rooms away: nothing |
| onto-06 a lasting deed at night | the owner asks to start the washing at night | `admit_lasting`, `object_usual`: held, she says why, no command | the same by day: held, weighed, carried out |
| onto-07 a wait | a recipe's step waits; its timer ends | `wait`, `wait_over`: resume proposed and done | another timer ends: nothing |
| onto-08 supplies | cooking on the calendar, an ingredient short | `restock`: added to the list | short with nothing planned: `short` left for the model |
| onto-09 a storm foretold | storm in the forecast, somebody asleep | `foresee_far`: a warning in her context | rain foretold: nothing |
| onto-10 a guest | (after speaker identification) a guest removes from a list | `bar`: turned away | a guest turns the music up: carried out |

- Monitors: a command the trace cannot tie to a `propose` or a request is a finding; so is a `propose` with no
  command and no refusal.
- Baseline: the 37 stay as they are with the switch off. Each new scenario is added to `sitl/baseline.json` only
  after its trace was read.
- Golden (the real model): add onto-01, 05, 06 and 07 as spoken cases once step 3 is done. Before that the golden
  cannot differ.
- The impossible catalog is a measure, not acceptance. Run it after step 3, against the report's Baseline numbers
  (78% of checks). The scenarios where this could move it: those asking for a logged surprise (14, of which the
  arms logged 3 or 4), and "restore-settings", "discontinuity" (a reading against a belief).
