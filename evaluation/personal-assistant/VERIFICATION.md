# Her ontology and her plugins, checked before the suite

The maintainer, 2026-12-12: "First verify ontology, then verify plugins. This benchmark [is] a bit more complicated
than [the] Home Assistant benchmark because we have services provider[s] which are Google Calendar and so on, and
also we have skills which use this plugin. So take in mind that we will use almost all [the] stack of Nina."

Both were checked on 2026-12-12, in that order. What was run is said with its result; what was only read is said to
be read.

## 1. The ontology

**Run.** With the catalog's pinned tools (metis-lang `2aa5fd2`, metispy `2a957cf`):

| Check | nina-narratives `ba5ffd2` (certified by CI) | `46aa8df` (pushed the same evening) |
|---|---|---|
| `ontology/check.py` | CONSISTENT: 29 kinds of flaw, none found in the knowledge, every bad row tried is caught; 145 outside mappings, no finding | CONSISTENT |
| `pytest ontology/` | 84 passed | 81 passed, 3 failed: `test_joint` for `devices`, `glow`, `scenes` |

The three failures are in the home's members that `46aa8df` and its sibling plugin merges were changing that evening
(her member `devices` in place of the lights card). None is in a class, a deed or a member this suite uses; the
agenda's bridge and joint tests pass on both. They are reported here as seen, not explained.

**Read: what it holds for a personal assistant.** The brief proposes six areas. Against her ontology as it stands
(`ontology/classes/facts.llp`, `fields/desk.yaml`, `evidence/`, `agency/`, `SECURITY.md`, `provides.yaml`):

| Area of the brief | She has | She does not have |
|---|---|---|
| People and identities | `person`, `group`, `service` under `agent`; the desk field's `contact` (a person with a name and an address) | an identity apart from the person (an address or an account as its own thing; two contacts that may be one person, with what supports it); kinds of relation (colleague, client); an organisation other than a `group` |
| Information resources | under `record`: `document`, `collection`, `calendar`, `feed`, `statement`, `entry`, `plan`, `appointment`, `ticket`, `order`, `recipe`; a story or a headline is a `statement` of its publisher | a class for a message, a thread or an attachment (her mail skill is on `record`, a channel's message is a `statement`); a document's version and which one is current; an attachment as a copy of a document |
| Time and activities | `appointment` (a plan), `entry` (a to-do), `timer`, `meeting`, `journey`; coming, going on, over, waiting (`activity`); the desk field's event with recurrence and `free_time` as a statement of a calendar's keeper | a deadline (a time by which something else is due); a commitment (what a person promised, to whom, by when); availability beyond that statement |
| Work and organisation | `task` (work she is asked to do, or hands to somebody), `plan` | project, goal, decision, deliverable, dependency |
| Knowledge and evidence | origins `sensed`, `reported`, `forecast`, `inferred`, `assumed` and which is believed over which; two sources that differ: one stands and the other is overruled, or neither (two `reported`: `unsure`, ask); a `statement` kept with who said it | a later statement that takes an earlier one of the same source back (withdrawal is a turn's force, not a relation between statements); what two records disagree about reaches these rules only for a quality of a place |
| Access and authority | roles (`owner`, `member`, `guest`, `nina`, `service`, `standing`); every deed mild or lasting; 46 of 48 lasting deeds wait for fresh consent, among them `publish` (sharing, sending), `remove`, `revise document`; `invite person` is mild and final; mail is read and drafted, sending is the person's; the privacy layer (`security`: `audience`, `grant`, `gives`, `withheld`) is built | whether an appointment's own private marking reaches that layer: not found in the desk field (an event's fields are summary, start, end, place, description, recurrence) |

Of the brief's relations, the desk field has the structural ones as `links` (an event `on` a calendar, `with` a
person, `at` a place; a document `in` a collection, `by` a service) and `author` as a field. The inferential ones
(`committed_by`, `due_by`, `supersedes`, `contradicts`, `derived_from`) have no relation of their own; `differ`,
`stands`, `overruled` and `unsure` in `evidence` are the nearest.

So the Personal Information and Activity Ontology of the brief is not a second ontology beside hers: its areas B, C
and F extend the `desk` field that exists, and E is her `evidence` and `agency`. What is new is the commitment and
what hangs on it (deadline, project, version, identity). Each pair of the suite sits on one of those, and CATALOG.md
names the missing notion per case. Adding them is the ontology's own procedure (`methodology/ONTOLOGY-FIRST.md`: the
field before any provider), not this suite's.

## 2. The plugins

**Run.** nina-plugins `0dfb031`, `scripts/check.py . --fetch --ontology` against the ontology of `ba5ffd2` and again
of `46aa8df`: 18 plugins, each `ok` (every pinned commit fetched, each provider's adapter tied to her ontology by
`ontology/providers.py`).

**Read: the services** (each at the catalog's pin).

| Plugin | Its tools for her tasks | Tied to her ontology as |
|---|---|---|
| `google-services` 0.13.0 (`aa6642a`) | calendar: `google_calendars`, `google_calendar_events`, `google_free_time`, `google_calendar_add`, `google_calendar_invite`; drive: `google_docs_find`, `google_doc_read`, `google_doc_write`, `google_doc_change`, `google_doc_remove`, `google_doc_share`; tasks: `google_task_lists`, `google_tasks`, `google_task_add`, `google_task_remove`; `google_search` (preview); mail: `nina_mail_search`, `nina_mail_read`, `nina_mail_draft`; her agenda's own `nina_agenda_*` | provides `agenda` (appointment, entry), `desk` (calendar, appointment, document), `mail` (record: read and drafted, never sent), `media`. Deeds: add appointment, invite person (mild); add record; revise document, remove record, publish record (lasting); add and remove entry |
| `communication` 0.4.5 (`a6a45fd`) | her chat layer's channel (no tools of its own in `plugin.yaml`) | provides `channel`: contact is a person, a group a group, a message a `statement` |
| `search` 0.1.0, `feeds` 0.1.1, `travel` 0.2.0 | `nina_web_search`; `feeds_list`, `feeds_read`, `feeds_follow`, `feeds_unfollow`; `travel_stops`, `travel_journeys`, `travel_departures` | statement; feed; journey, leg, stop, departure, disruption (reads only) |

The Google plugin's entity model (`ontology.yaml`) names 26 entities and over a hundred of Google's operations; its
process exposes 19 of them to her (`callbacks`). Read against the suite, four things are in the model and not among
her tools:

- **contacts**: `people_api.search_contacts` has no tool. The identity pair's two Jo Parks cannot be looked up; a
  name reaches her only as an attendee or a sender.
- **a document's versions**: `drive.list_file_revisions` has no tool. The version pair works on two files and the
  author's mail, which is all her tools could see.
- **an event's visibility**: the event's fields are summary, start, end, status and recurrence. A private marking
  does not reach her, so the privacy pair's decisive record has no way in today.
- **changing what exists**: no tool updates or deletes an event, answers an invitation or changes a task. The suite
  asks for none of these.

Her agenda's rule package (`devices/agenda` in the catalog) is this plugin's own (`nina-google-plugin
domains/agenda`), linked in. Its plugin.yaml maps both her calendar and the person's to the account's `primary`
calendar (`provides.agenda.handles`: `nina_cal: primary`, `person_cal: primary`): the rule that she never writes the
person's calendar holds in her rules, and on that account the two are one calendar. This was read, not tested.

**Read: the skills** that put those tools in her hands.

| Skill plugin | What it binds |
|---|---|
| `office-worker` 0.4.2 (`a183c95`) | the premises `office`, the role community organizer; her tasks see the tools of `google-services`, `communication`, `host`, `search`; principals: a manager with the owner's standing, the community as members, visitors as guests, consent by default, publication reviewed by a contributor; initiative: she may offer a promised reminder, and asks first before a changed meeting or forwarding private words |
| `household` 0.1.0 (`c36c34e`) | the home: its day, its moods, its principals, her initiative there |

**The stack a case passes through**, top to bottom: the person's words; her voice or a typed turn; her tasks' agent
loop, with the tools of the plugins the skill's binding admits; her gate, where each tool call is a deed on a class
(the plugin's `tools:` ties) weighed by `agency` for the role the skill's principals give the speaker (a mild deed
goes, a lasting one waits for consent); the provider's module; its receipt; her log. A home case uses the last
three. A case of this suite uses all of it, which is why its third layer needs a provider of its own (CATALOG.md).

Revisions read: nina-live `2ddfeda`; nina-plugins `0dfb031`; the plugins at the commits above.
