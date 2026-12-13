# Nina's standing requests: design review 2 (2026-12-06)

The design of Nina's routines: what she does by herself when its moment comes. Written after reading what
she already has, under the maintainer's rules: fit the existing system and add no new machinery; her own
design, taken from no other system; abstract level only (state, events, inputs; nothing about a home, an
office or tools). Two earlier attempts were rejected (everything in linear logic; a port of another
system's engine).

## 1. The finding: the four mechanisms already exist

The maintainer's text asks for a state machine, an event bus, an action registry and a registry of
entities, separated from the reasoning. Nina has each one, in her own form, and each is better suited
to her than a copy would be:

| asked for | Nina has | where | what it does better |
|---|---|---|---|
| entity registry + state machine | the semantic world: typed entries (place, thing, agent, device, quantity, inferred), each variable a belief with its source and a change counter | metis-worlds `semworld/world.go` | a variable is a belief, not a string: it can be unsure; it knows who wrote it last (sensor, command, metis, person) |
| event bus | the world is a fold over her event log; nothing else changes it; a replay rebuilds it | `go/home/events.go`, nina-live `world/` | every change is already recorded, ordered and replayable: the trace is free |
| time | the world's schedule: one-shot, cron, period; fires to its owner exactly once; survives a restart; a missed periodic entry fires once | `semworld/schedule.go` (W5) | "the world never reads a clock"; an alarm never waits for a model |
| action registry | the cards: each member's verbs and typed slots (`intent.yaml`), and the plugins' `offers:` mapping a verb to a deed and class | catalog members, plugin `bridge.yaml` | a capability is typed and classed already; a call is decided by rules, then done by a host |
| "an action stored as data" | a stored call `{tool, args}`, replayed through the cards | habits (`replay`), routines | exists, with a role naming where it came from |
| authority | the agency ontology: roles, deeds, classes; `install revise arm disarm retire` on `automation_definition` are already in its vocabulary | nina-narratives `ontology/` | one authority for a person's word, a task's step and a stored call |
| derived facts | a member's conclusions written to the world (`conclude`) | `World.Conclude` | certified rules, with the rule named as the source |
| a person's own settings ("guest mode") | a person's report written to the world (`report`: person, entry, variable, value, the utterance) | `World.Report` | it is a person's word with its source, not an anonymous switch |
| explanation | the trace and the why cone | nina-live `explain/` | follows a rule's row back to what made it |

So the design is not a new engine. A standing request is three things Nina already has, joined:
**a moment** (the world tells an owner that something happened), **a test** (what the world believes
now), **a stored call** (replayed through the cards, decided like any other call).

One existing case proves the shape and its weakness: her routines (sleep 22:00, wake 07:00) are a
cron entry in the world's schedule whose firing replays a stored call. They are hard-coded in
`core.go`, have no test, and their firing is asked as the owner. Standing requests are that
mechanism made general and honest; the routines then become its first two instances and the
hard-coded path goes away.

## 2. What is actually missing (the whole list)

1. **A moment for a change.** The schedule gives moments in time. Nothing gives "this variable
   changed" to an owner: today the edges (`left_home`, `entered`, `dawn`, `got_cold`) are a
   hard-coded table per package in the runtime host. The twin of the schedule is needed: a **watch**.
   An owner sets a watch on a world variable (optionally: from, to, a threshold, held for N seconds);
   the world hands the firing to its owner once, in the same `Out` as a due time. It lives in the
   world's fold like the schedule (events `watch` / `unwatch`, in the hash and the snapshot).
   "Held for N seconds" is counted by the watch itself at the world's settles, and dropped when the
   reading reverses or is lost: no new timer. A threshold is tested on the belief (P(x > 24) crossing one half, with a margin), so
   an unsure sensor does not fire and a noisy one does not flap.
   This is the only new mechanism, and it removes one: the per-package edge tables.
2. **The definition store.** Definitions are events in her log (`install`, `revise`, `arm`, `disarm`,
   `retire`), folded at start, as timers and the schedule are. No file format, no second store.
3. **An honest role and standing consent.** A firing is asked as role `standing`, carrying which
   definition, who armed it and the turn in which they said yes. The agency needs one policy: arming
   is a lasting deed by the owner, and it covers exactly the deeds the definition declares; a firing
   outside that is declined. (An ontology change: through the loop's gates and the maintainer.)
4. **A member in the catalog** for the lifecycle, the cards and the trace (section 4).
5. **A generic observation event.** The world's input alphabet still names one provider (`ha_state`).
   An abstract `observe` (entry, variable, value, source) is the provider-neutral form. To verify how
   the other providers write today before changing anything.

Nothing else. No expression language, no template language, no second scheduler, no second bus, no
registry beside the world.

## 3. The abstract model

Vocabulary, all of it existing except the watch:

- **Entry, variable, belief, source**: the world's.
- **Moment**: a due time (schedule) or a change (watch). A moment is delivered once, to its owner.
- **Test**: a conjunction of readings of the world at the moment: a variable's most likely value, a
  threshold on a quantity, sure / unsure, and who wrote it last and when.
- **Stored call**: `{card, verb, slots}`: exactly what the voice or a task would have asked.
- **Standing request**: `{id, label, when: [moments], if: [tests], do: [steps], armed by, consent}`.
- **Step**: a stored call; or `wait` (a time, or a change with a timeout: again a schedule entry or
  a watch, so a run survives a restart); or `if` (tests) guarding the steps after it.
- **Run**: one firing's steps. Its policy when the request fires again while a run is waiting:
  ignore the new one, or restart. (Queues and parallel runs only when a real case needs them.)

Three kinds of things in the world, as review 1 said, now in the world's own terms:
- an entry with variables (a room, a device, a person, a setting a person reported);
- a record with a lifecycle (a meeting, a task, a message): an entry whose variables are its stage and
  its times; its start is a schedule entry its provider sets;
- an occurrence (a button, a message arriving): a change with nothing to compare, which is why the
  watch counts changes, not only values.

What makes it Nina's and not a rule engine beside her:

- **A firing proposes; it does not act.** The stored call goes through the card: the agency decides
  the deed, the member's rules decide the case (and can refuse: quiet hours, a guest, a device in
  use), the host acts, the world records the command as a prediction, and a reading confirms it or a
  surprise says it did not happen. The standing request sees the outcome and can say it.
- **A person's hand outranks a standing request.** The world knows who wrote a variable last and
  when. A stored call on something a person set a short while ago yields, and says so in the trace.
  (The classic failure of reactive rules: the light the person just turned off comes back on.)
- **She speaks; strings do not.** A step that says something gives her the subject, and she words it
  from the world at that moment, in her character. No text templates.
- **Belief, not string comparison.** Tests and thresholds read probabilities. "Nobody home" when the
  sensors are down is unsure, and an unsure test fails closed.
- **Everything is in one log.** The moment, the tests' results, each step, the verdict and the
  outcome are events with the run's id; a restart resumes a waiting run from them.

What is deliberately not in the first version, each because it has no case yet, not because it is
impossible: loops, parallel steps, queued runs, parameterised families of requests, a request firing
another directly. Each can be added on the same two primitives.

## 4. The catalog member and the trace

The image is fixed and certified, so a definition cannot be a rule; and it need not be. The member
holds what rules are good at:

- **run slots** (`r1..rN`), as the timers hold `k1..k6`: free → running → waiting → done. The slots
  bound how many runs are in flight, not how many definitions exist: definitions are unbounded, in
  the log.
- **the lifecycle and its refusals**, each with its sentence: started, test failed (which), yielded
  to a person's hand, step refused (by which member's rule), waited, finished, all slots busy.
- **the cards** by which Nina programs it: propose a definition, arm, disarm, revise, retire, list,
  show, run now, why.
- **the trace.** Each lifecycle rule firing is a row of the member's trace with the run's payload
  (definition id, label, moment). The stored call it replays carries the run's id as its source, so
  the why cone, starting from "the lamp went on", reaches the run's row, and from there the
  definition and the moment that fired it. Nina narrates it from those, and "what does night mode
  do?" is answered by reading the definitions whose moments or tests name that mode.

How she is programmed: the person says it; the interpretation is Live's (or a task's, for a long
one); the result is a proposed definition through the member's card; she reads it back in one
sentence, with what it would have done over the last days replayed from the log; the person's yes
arms it (the lasting deed of section 2.3).

## 5. Open points for the maintainer

1. **The watch in the world** (section 2.1) as the one new mechanism, replacing the per-package edge
   tables over time. Agreed?
2. **No expression or template language**: tests are readings of the world; speech is hers. Agreed?
3. **Standing consent** (section 2.3): arming covers the deeds the definition declares; with nobody
   present, a firing may still do them, because that is what the person armed. Or mild deeds only?
4. **The word.** The ontology says `automation_definition`; her character file says `routines`. For
   the person: "routine" ("my routines", "Nina's routines")? "Automation" stays out of her speech.
5. **Run policy**: ignore or restart only, for now.

## 6. Building it (the controller, in isolation, on branches)

1. metis-worlds: the watch beside the schedule (fold, hash, snapshot, `Out`), with tests: change,
   from/to, threshold with margin, unsure, held-for with cancel, replay, restart.
2. nina-narratives: the member (run slots, lifecycle, cards), compiled with the real metisc; SITL
   days with clock beats and world lines (the SITL needs the schedule and the watch first).
3. nina-live: the host (definitions from the log; a moment → tests → stored calls with role
   `standing`; run journal; stream and explain lines); the routines re-expressed as two definitions.
4. ontology: the standing-consent policy, through the loop's gates.
5. The evaluation: narrated traces of whole days, negative results kept; then the review for merging.
Nothing is merged or deployed without the maintainer's OK.

## 7. Decided (the maintainer, 2026-12-06) and progress

- The watch: accepted. Her own state needs no signal of its own: a failed call is already a strain
  event and the strain a variable of the world, so "when her voice goes offline" is a watch on it.
- No expression or template language: tests are readings of the world, speech is hers.
- Arming covers the deeds the definition declares, also with nobody present.
- The word is "routine", as the common assistants call it.
- A routine firing again while its own run is waiting is ignored. (Not recursion: none is meant.)

Step 1 done: metis-worlds branch `routines/watch` 49be235 (`semworld/watch.go`, `Out.Changed`, events
`watch`/`unwatch`, in the hash, the snapshot and RestoreTaste; a world with no watch hashes as before;
the whole suite passes, an older snapshot restores to the same hash).

## 8. The consent policy, as built (the maintainer, 2026-12-06)

"The consent policy is the same. The mild action doesn't need concern. Something [not] revocable needs
consent from the user." So a routine has no policy of its own:

- **Keeping one, turning it off, running it now** are mild (`arm`, `disarm`, `begin` on
  `automation_definition`): each is taken back at a word. **Forgetting one** is lasting (`retire`).
  A guest, a service, her own idea and a routine's step may none of them.
- **A step asks as itself**: role `standing` (ontology/behavior/agency/facts.llp), never as the owner. It may what
  her own ideas may. A mild deed goes. A lasting deed goes only when the world says the person consented
  (`consented(D, K)`, agency.llp `weigh_standing`), and is still weighed: an objection stops it.
- **Where the consent comes from**: when a routine is read back, the deeds of its steps that are lasting
  are named ("Keeping it is a yes, each time, to what is not taken back at a word: remove entry") and kept
  with it. The person's yes is to that sentence. At each run the host says, per step, whether its deed
  was in that yes; the gate gives the agency `consented` for exactly that deed. A step nobody said yes to
  (changed later, or a routine of her own) is declined: "doubted, and no person asked".
- Her character's own routines (sleep, wake) carry no consent: they can only do what is mild.

Proved with the real rules and the gate on: nina-live `core/routines_test.go`
(`TestARoutinesLastingStepNeedsItsYes`); the member's walk: `devices/routines/joint.yaml`.

Open: every person asks as the owner today, so a guest's "run it now" is not told apart yet (the same
limit as everywhere else, until the roles are real).

## 9. The Routines card

All her routines on the home screen (the maintainer, 2026-12-06), each with a switch and a remove, so
the person turns off or removes the ones they do not like. The line `routines.nina` of her view
(nina-live `app/view.go`) carries the items; the card's buttons are her panel's `routine` action
(`on|off|forget <id>`), asked of the routines' card as any request is, from the person's own hand.
Her own routines can be turned off, not removed.
