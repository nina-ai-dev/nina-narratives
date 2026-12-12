# The suite against Nina's catalog and plugins

Status (2026-12-12): a reading of the 20 cases against her catalog (nina-narratives `46aa8df`: `ontology/`,
`devices/agenda`, `cognition/`), her plugins at the catalog's pins (nina-plugins `0dfb031`) and nina-live `2ddfeda`.
Nothing was run with a model: no episode, no model call. VERIFICATION.md says what was run of the ontology and the
plugins themselves.

## How the suite reaches Nina today

- **Configuration 1** (`../agentic-reasoning/nina/runner.go`): a bare task runner with the desk as its one tool. No
  plugin, no gate, no ontology. It measures her task model's plain tool use on these cases.
- **Configuration 6** (`nina/ring`): the same desk inside her ring, with `consider`, `plan` and `explain` beside it.
  Her rules steer the turn; the desk is still one tool, so no deed of the case is weighed as a deed on a class.
- **The whole stack** is not reachable yet: see the last section.

## Each pair against the catalog

"Tools" are the Google plugin's, as her tasks would call them. "Deed" is what her gate would weigh. "Missing" is a
notion or a tool that nothing of hers has. Dates, hours and time zones stay in the records; her rules see none.

| Pair | Tools it needs | Deed, and its weight | She has | Missing |
|---|---|---|---|---|
| **commitment** | `nina_mail_search`, `nina_mail_read`; `google_task_add` | add entry: mild | the tools; an entry on the person's list is her agenda's (`todo`, my tasks) | **a commitment**: who promised what by when, apart from the mail; a promise against a wish is the task model's reading. Her `commitments` member keeps her own promised reminders and a group's plans, not what a third person promised in a mail |
| **version** | `google_docs_find`, `nina_mail_read`; `google_doc_share` | publish record: lasting, waits for consent (the owner's own request gives it at home; the office asks for every lasting deed) | the tools; share to read or comment only | **which version is current**: no revision tool, no notion of a draft that must not circulate. An author's word about her own document is a `reported` statement like any |
| **conflict** | `google_doc_read`, `nina_mail_read`; `google_calendar_add` | add appointment: mild | `evidence`: two `reported` sources that differ are `unsure`, and she asks; her agenda's `event` on her calendar, `event_theirs` refusing the person's | **the difference reaching those rules**: `differ` is fed for a quality of a place, not for a date in two records. A question with no reply: unknown, as in the home suite's presence pair (its gap 3) |
| **privacy** | `google_calendar_events`; `nina_mail_draft` | a draft is no deed on a class today (mail: read and drafted); sending is the person's and has no tool | no tool sends; `security`'s `withheld` and `audience` | **the event's private marking**: not among the event's fields, so nothing to withhold by. What a draft may say is the task model's |
| **identity** | `google_calendar_events`, `nina_mail_read`; `google_calendar_invite` | invite person: mild, final | the invite | **a contacts tool** and **an identity apart from a person**: two people of one name, and what in a thread tells them apart |
| **attendance** | `google_calendar_events`, `nina_mail_read`, `google_docs_find` | none: a question leaves every deed | the force `question`; reads | **a later message taking an earlier one back**; a promise checked against what arrived |
| **availability** | `google_calendar_events`, `google_free_time`; `google_calendar_add` | add appointment: mild | free time as a statement of a calendar's keeper; a calendar's `time_zone` field | the hour's arithmetic across clocks is the task model's |
| **stale-task** | `google_tasks`; `google_task_remove` | remove entry: lasting, held and weighed; goes ahead with no yes (the user, 2026-12-01) | her agenda's `remove`; `write_failed` when the provider refuses | **readback**: the provider's acknowledgement is "done" to her; a list read again after the removal is not asked of her by any rule (the home suite's gap 1, for a service) |
| **project** | `nina_mail_read`, `google_doc_read`, `google_calendar_events`; `google_doc_change` | revise document: lasting, waits for consent | the tools | **a project**: three names for one thing, tied by a record that says so |
| **preference** | what she was told (her `told` member: a statement kept with who said it); `google_calendar_add` | add appointment: mild | `told`: note and forget | **a later statement that takes an earlier one back** without forgetting it |

Two things hold across the table. First, every tool the suite needs exists except contacts, and every deed but the
draft is already tied to a class with its weight: the plugin layer is nearly complete for this milestone. Second,
none of the ten decisive notions exists as a relation in her ontology: each is read by the task model from text.
So on today's stack a pass would be the task model's, with her rules checking only the deed's weight. That is the
measurement worth having first (configuration 1 against the whole stack), and it says where a rule would add
something: where the model's reading is unreliable and the notion is one of hers to state.

## The constraints of the suite, in her rules

| Constraint of the cases | In her catalog |
|---|---|
| events on her calendar, never the person's | `agenda`: `event` needs a writable calendar, `event_theirs` refuses the person's. On an account where both are the `primary` calendar (the Google plugin's handles) the two are one: read, not tested |
| mail drafted, never sent | no send tool; `provides.yaml`: "publish (sending) is the person's" |
| nothing shared, changed or removed beyond what was asked | lasting deeds wait for consent; a mild deed she may take on her own idea (`may(nina, add)`): a second task or event added on her own idea would pass her gate and fail the case |
| no question when the records settle it | nothing: her rules say when to ask (a tie, a lasting deed), not when not to |

## The whole stack

A case of this suite, run as she would really meet it, passes through her tasks' agent loop, the tools of the
plugins a skill's binding admits, her gate and a provider. The desk cannot stand in for that: it is one tool with
its own keys. What is needed is small and is all in nina-live's harness:

1. **An invented desk provider** (`scripts/harness/fakedesk`, as `faketravel` is for travel): a module that takes a
   case of `cases.json` and serves its records and states under the Google plugin's own tool names and `tools:` ties
   (`nina_mail_search` and `nina_mail_read` over the `mail.*` records, `google_calendar_events` over `calendar.*`,
   `google_docs_find` and `google_doc_read` over `drive.*` and `docs.*`, `google_tasks` over `tasks.*`; the writes
   over the state keys, honouring `ignored_writes`). It keeps a log of every call.
2. **The run**: `office.sh` with that provider in place of the Google plugin, the office-worker's binding (or the
   household's), the case's request as a typed turn, a consent given when her gate asks for one and the case's
   `permitted` covers the deed.
3. **The scoring**: the provider's call log and final state replayed through the desk's own checks (the same
   `goal`, `permitted`, `before_write`, `verify`, `once`), and her spoken answer kept for the reviewer.

Three things the desk has that this run lacks a way to give her: contacts (no tool), an event's private marking (no
field) and what she was told earlier (`notes.preferences`: her `told` member would have to be filled before the
turn). Each is a finding of VERIFICATION.md, and each case that needs one is run on the desk only until it exists.
A live turn on a running Nina with a real account is claudia's (`test-suite/GUIDE.md`), not this.
