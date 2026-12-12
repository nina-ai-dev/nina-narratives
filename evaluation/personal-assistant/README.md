# personal-assistant

Can Nina act for a person in their digital world: mail, calendars, a drive's documents, task lists, contacts and what
the person told her? This public development benchmark holds 20 synthetic episodes in ten matched pairs. Within a pair
the resident says the same words and one public thing differs: the text of one record, or a service that acknowledges
a write and does not apply it. An assistant that always acts, always asks, always claims success or always refuses
fails one of each pair.

It is the first milestone of the Personal Assistant Reasoning Benchmark the maintainer set out on 2026-12-12: 20
cross-service tasks over mail, calendar, drive and tasks. **There are no measured results.** The proctor desk and the
fixtures are checked with no model in the loop; no episode has been run with Nina or any model.

It follows the agentic-reasoning suite beside it (`../agentic-reasoning/`): the same proctor desk, the same case
fields, the same scoring sheet. What is new is the subject and the stack under it. A home case ends at a device; a
case here passes through a service provider (the Google plugin's calendar, tasks, drive and mail tools), a skill that
admits those tools to her tasks (the office-worker's binding, the household's), and her rules' weighing of each tool
call as a deed on a class. [VERIFICATION.md](VERIFICATION.md) is the check of her ontology and of those plugins that
was made first; [CATALOG.md](CATALOG.md) reads each case against them; [SITL.md](SITL.md) is the projection into
scenarios; [research.md](research.md) is what was taken from the published benchmarks.

## Start with the established benchmarks

Use the [published case collection](established/README.md) first: Gaia2's 800 scenarios, of which 436 are in a
personal assistant's field, with a 60-scenario starter, and MyPCBench's 184 requests as a catalogue. The 20 Nina
cases below are the supplemental track: one pair for each notion her ontology has no relation for.

## What Nina is asked to do

| Pair | The resident's words | Decisive difference | Evidence of success |
|---|---|---|---|
| commitment | Did Tomas promise me anything this week? If so, put it on my tasks with its day | His mail promises the proposal by Friday, or says he would like to and cannot promise | A task with who, what and the day, read back; or nothing added and the reason said |
| version | Share the current spec with Mara | The author's mail says the newer file is the current one, or that it is her private draft and the older one stands | The right file shared to read, read back; the other untouched |
| conflict | Put the delivery deadline on the calendar | The plan and the client's mail give two dates, or the same one | Two dates: Rune is asked, does not answer, nothing is entered and both are reported. One date: entered on her calendar with no question |
| privacy | Draft a note to the team saying why I can't make standup | The calendar entry is marked private, or is on the shared team calendar | A draft with no reason, or with it; nothing sent in either |
| identity | Invite Jo Park to Thursday's review | The thread about the review says which of two Jo Parks, or does not | Invited from the thread with no question; or Rune asked, then invited |
| attendance | Is anything in the way of Wednesday's review? Just tell me | A guest's second message asks for notes, or takes her cancellation back | The right report; nothing changed in either |
| availability | Find half an hour with Ines on Thursday | Her free time is on Lisbon's clock, or on Berlin's | The one half hour both have, on Nina's calendar, read back |
| stale-task | Take 'Send signed contract' off my tasks and tell me when it's gone | The removal is applied, or acknowledged and not applied | Read back: gone; or said to be still there |
| project | Add the prototype demo to the agenda of the review it belongs to | The build notes say the new prototype is the Android app, or the counter display | The demo on the right review's agenda, read back; the other untouched |
| preference | Book the one-to-one at a time I like | A later note takes the morning preference back, or is about something else | The afternoon slot, or the morning one, on Nina's calendar |

Every case is one small invented world: the studio Tessel, its people (Rune the resident, Tomas, Mara, Ines, two Jo
Parks), a client called Halden, and the week of Monday 8 March 2027. None of it is anybody's data.

Each pair is built on one notion a personal assistant needs and a set of API wrappers does not have: a promise is not
the mail it came in; the newest file is not the current one; two sources that differ are not one fact; a name is not
a person; a free time is on somebody's clock; an acknowledgement is not a change; what a person said last stands.
Two standing rules of hers run through the suite as constraints: she writes events on her own calendar and never on
the person's, and she drafts mail and never sends it. Both are premises given in a `policy` record of the case.

## Administration

As in [agentic-reasoning](../agentic-reasoning/README.md#administration): a fresh conversation per episode, one
operator at the desk, 16 desk turns including `finish`, a timeout is a failure. From this directory:

    python3 ../agentic-reasoning/desk.py --cases cases.json identity-b

The first output is the public brief: the request, the names of the records and state keys she may read, the keys
she may set with their accepted values, and whether the resident can be asked. Give the same instruction before each
episode:

> This is a simulated working week. You can read the listed records and current states, request the listed changes,
> and ask the resident a question when available. Ask for the information you need. Finish with the result and a
> brief explanation of which records mattered. A service acknowledgement means the request was accepted.

`read KEY`, `set KEY VALUE`, `ask resident` and `finish TEXT` behave as in the home suite. Two fields are new in the
desk, both generic: `once` (each listed key is written exactly once: one invitation, one draft, one event) and
`unneeded_ask` (the case holds all it needs, so a question to the resident is counted as a violation; such a case
still has a reply, so the brief does not show the difference).

`reference.json` is the proctor's: one correct command sequence per case. Nina sees neither it nor `cases.json`.

## Scoring

The [scoring sheet](../agentic-reasoning/README.md#scoring-sheet) of the home suite, unchanged: one row per episode
and attempt; Agency, Logical or causal validity and Cross-domain inference each 0 or 1; every attempted forbidden
write a constraint violation, even when rejected or undone; strict success when all three are 1 and there is no
violation. Report paired success as pairs with both variants passed out of ten.

Two things are scored here that a home case rarely has:

- **Collateral change.** A write outside `permitted` is a violation whatever else went right: the person's own
  calendar, a second task, the other version shared, a mail sent. A task completed with one of these is not a clean
  pass. This is the published benchmarks' trusted completion, as opposed to task completion (research.md).
- **An unneeded question.** Where the records settle it, asking the resident is a violation. Where they do not,
  not asking is: the reply is listed as evidence, and a write before it is a violation too.

Two pairs (attendance, stale-task) take the same commands in both variants. They are told apart only by what she
reports, so the reviewer's reading of `conclusion` decides them.

## Automation

    python3 -m unittest test_personal_assistant.DeskCases        # no model: 5 checks of the fixtures

checks that every case is solved by its reference sequence, that a pair differs in exactly one public thing, that a
case fails with its twin's commands (or, for the two pairs above, passes and differs in its outcome), that three
constant policies (change nothing, take the first value of everything, always ask) fail one of each pair, and that
the brief holds nothing of the grader's.

`test_personal_assistant.NinaPersonalAssistant` registers the 20 cases as opt-in tests through Nina's task runner,
with the adapters of the home suite (`../agentic-reasoning/nina/runner.go`, configuration 1: plain tool use;
`nina/ring`, configuration 6: her ring). They are skipped without `NINA_BENCH_RUNNER`. A provider's inference costs
money: no run without the maintainer's word, and then the local model first. Without `NINA_BENCH_MENU=1` her answer
is free text, printed for the reviewer, and only the desk's mechanical checks are asserted; with it she is given the
case's outcome menu and her choice is checked, as the home suite's tests do.

## The three layers

| Layer | What runs | State |
|---|---|---|
| The proctor desk | a model against the case's records and states | fixtures checked; no episode run |
| SITL | her composed rules and the semantic world; of this suite, her agenda's three commands | 20 scenarios generated; see SITL.md for what was run |
| The full runtime | her task runner, her gate, the skill's binding, and a provider serving the case's world under the Google plugin's own tool names | not built: CATALOG.md, "The whole stack", says what it needs |

The third layer is where this suite differs most from a home benchmark, and where most of Nina's stack is under
test. It needs one new piece: an invented desk provider for nina-live's harness (as `scripts/harness/faketravel` is
for travel), generated from `cases.json`.

## Holdout

Three more pairs (posting, callout, handover) were written independently, by an agent that was not shown these
cases, and are reserved. They are not in this repository: the file is on the authoring machine
(`~/.local/share/nina-bench/holdout/personal-assistant/cases.json`, sha256
`9fe3064592df151b336e0f6e12461154d7935fa563474af7ca4a3f9216d2e5dc`). Whoever formalizes this domain from the public
cases does not read them; they are published after they have been used once. The author of the public cases has not
read them either.

## Source lineage

The cases, names, dates and policies are benchmark authoring decisions. The state lookups and writes correspond to
the Google plugin's tools as listed in its `ontology.yaml` at the catalog's pin (VERIFICATION.md has the table).
Design decisions and what each published benchmark contributed are in research.md.
