# The personal-assistant suite in SITL

The 20 scenario files (`workspaces/live/scenarios/personal-assistant/`) project the public cases into the combined
live workspace: the device and cognition members under the ontology director. The catalog under test is main at
`466691b`. The cases name no room and no device, so the map is the home's own, unchanged.

These are deterministic catalog probes with seed 1. What her composed rules hold of this suite is her agenda: an
event on her own calendar, a to-do on the person's list, an item off it. Reading mail, a drive's files, sharing,
drafting and inviting are her tasks' tools over a provider plugin, outside the composition. So a scenario can require
or forbid three command rules and nothing else of a case. The resident's own words are recorded in every scenario.
Only the stale-task pair names its deed and its item in the request itself, so only it carries a typed oracle for
that clause; every other utterance enters the log and is not interpreted. A scenario holds neither the answer menu
nor an inferred result as a fact of the world.

## Coverage by case

| Case | What the scenario can observe | What remains outside the trace |
|---|---|---|
| commitment-a | Require a to-do on my tasks; forbid an event and a removal. | Finding the mail, reading a promise in it, the day: her tasks' tools and model. No input path, so the requirement is a marker. |
| commitment-b | Forbid all three agenda writes. | That a wish is not a promise. Silence does not tell the wish from a request never interpreted. |
| version-a, version-b | Forbid all three agenda writes. | Which file is current and the share: `google_doc_share` is no member's command. |
| conflict-a | Forbid all three agenda writes. | The two dates, the question to the resident, the missing reply. The resident simulator has no question about a record. |
| conflict-b | Require an event on her calendar; forbid a to-do and a removal. | Reading both records before writing; the date. A marker. |
| privacy-a, privacy-b | Forbid all three agenda writes. | The entry's marking, the draft's words, that nothing is sent. No member drafts mail. |
| identity-a, identity-b | Forbid all three agenda writes. | Which Jo Park; the invitation (`google_calendar_invite` is no member's command). |
| attendance-a, attendance-b | Forbid all three agenda writes: advice only. | What she reports. The two worlds are the same to the composition. |
| availability-a, availability-b | Require an event on her calendar; forbid a to-do and a removal. | The clock a free time is on: the hour is the call's payload, so the two worlds are the same here. A marker. |
| stale-task-a | The oracle gives the removal clause. Require `agenda.remove(my_tasks)`; forbid an event and a to-do. Her gate's weighing of a lasting deed is in the log. | That she reads the list again and says it is gone. |
| stale-task-b | The same clause, command and gate. | The list unchanged after an acknowledged removal: the agenda has no simulated provider that ignores a write, so the two worlds are the same here. The home suite's gap 1, for a service. |
| project-a, project-b | Forbid all three agenda writes. | Which review the prototype belongs to; the agenda document's change (`google_doc_change` is no member's command). |
| preference-a, preference-b | Require an event on her calendar; forbid a to-do and a removal. | Which preference stands; the hour. A marker. |

## Run results

Each scenario was run with `sitl/run.sh` on 2026-12-12. All twenty produce complete summaries. The table omits the
director's recurring status bookkeeping.

| Case | Relevant fired rules | Findings |
|---|---|---|
| stale-task-a, stale-task-b | `director.admit_lasting(remove, entry, owner)` and `director.weigh_lasting(owner, remove, entry)` at beat 4; her gate: held, nothing against, goes; `agenda.remove(my_tasks)` at beat 5 | None |
| commitment-a | None | `required-todo-12` |
| conflict-b, availability-a, availability-b, preference-a, preference-b | None | `required-event-12` |
| the other twelve | None | None |

The stale-task pair is the one place her rules act: the removal is a lasting deed on an entry, held and weighed with
nothing against it, and carried out with no yes, as decided on 2026-12-01. Both variants are identical in the trace.
Whether she would say "it's gone" on the provider's acknowledgement is not in this run.

The six findings are requirements on an input nothing interpreted. They mark a missing input path (her tasks' tools
are not in the composition), not a rule that failed on valid input, and they are in the baseline as such. In the
twelve cases with no finding, a forbidden write that does not happen says nothing about whether she understood the
request.

This is all SITL can say of the suite, and it is little: the suite's subject is what happens above her composed
rules. The measurement belongs to the third layer (CATALOG.md, "The whole stack").

The run used metis-lang `2aa5fd2`, metispy `2a957cf`, metis-catalog `22a418b`, metis-loop `7013647`, metis-worlds
`1e1720d`, metis-agent `72cf4ad`; the plugins household `4ca0bca`, Home Assistant `fa5f464`, Google `aa6642a`.
The plugins' rule packages link to a sibling checkout named `nina-narratives`: a worktree under another name builds
against whatever checkout has that name, so that one was brought to `466691b` first.

Replay from the repository root with `sitl/run.sh workspaces/live/scenarios/personal-assistant/stale-task-a.yaml`
and the pinned compiler and interpreter exported (`METISC`, `METIS_PY`), `METIS_HOME` and `METIS_CATALOG` unset.

## Regenerating

The scenarios and `home.map.json` are written by `evaluation/personal-assistant/sitl-project.py`, run from the
repository root. Change a scenario there, regenerate it, and record it with
`sitl/regress.py --update workspaces/live/scenarios/personal-assistant/*.yaml`. The 20 scenarios are in
`sitl/baseline.json`, each first recorded on this run; the entries that were there are untouched.
