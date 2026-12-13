# Established personal-assistant benchmarks

The 20 Nina cases beside this folder are diagnostics written for her. This folder is the published material to use
first, as the home suite does with HomeBench. Five sources named by the maintainer on 2026-12-12 were opened and
checked at their own pages; two can be taken as data, three cannot be used for her as they are. Keep results for
each source separate.

| Source | Checked | What is there | For Nina |
|---|---|---|---|
| Gaia2 | Dataset public, not gated, CC BY 4.0, "for benchmarking purposes only". 800 scenarios in five capabilities of 160 (execution, search, adaptability, time, ambiguity); `mini` is 160 of the same 800. | Each scenario carries its whole world (the apps' records), the request, timed environment events and the reference actions. | **Extracted.** 436 scenarios have every reference action in mail, calendar, contacts, messages, chats or files. |
| MyPCBench | Repository public, MIT. 184 tasks with weighted rubrics, six behavioural types. | Requests and rubrics. The world (one persona's records across 17 apps) is only inside a virtual machine image, rebuilt daily; its generator is not published. The rubrics judge a computer-use agent's screen work. | **Extracted as a request catalogue.** Not administrable to her without the image: she drives no desktop. 21 tasks stay within mail, calendar, chat, files and the work suite. |
| AppWorld | Repository public, Apache 2.0. 750 tasks, nine apps, 457 APIs. | Tasks and data come as encrypted bundles that the project's own package unpacks, and that it asks to keep out of public text. | Not extracted: needs its package installed and run. A candidate for a later round, its data kept local. |
| ClawBench | Dataset public, Apache 2.0. 153 tasks in the V1 file. | Tasks on live websites (food delivery, tickets, job applications), with a request interceptor at the last step. | Not usable: she has no browser, and her tests reach no real service. |
| APEX-Agents 1.1 | Dataset gated (terms to accept with an account), CC BY 4.0, "exclusively for model evaluation", no scraping. 240 tasks in 31 worlds of investment banking, law and consulting. | Runs in the publisher's container harness. | Not extracted: the terms are the maintainer's to accept, and the work is professional services, not a person's own desk. |

## Gaia2 against her tools

A scenario is in scope when every action of its reference solution is in one of her services' apps. Its `support`
says what the reference needs of her, at the catalogue's pins (VERIFICATION.md):

| Capability | In scope | Answer only | Tools she has | Has, mail as a draft | Lacks a tool |
|---|---:|---:|---:|---:|---:|
| execution | 64 | 0 | 5 | 9 | 50 |
| search | 160 | 160 | 0 | 0 | 0 |
| adaptability | 60 | 0 | 1 | 3 | 56 |
| time | 69 | 0 | 3 | 18 | 48 |
| ambiguity | 83 | 10 | 5 | 8 | 60 |
| all | 436 | 170 | 14 | 38 | 214 |

- **Answer only**: the reference only tells the person something. The 160 search scenarios are all of this kind. The
  reference does not record what it read, so a search scenario may read an app outside her field (flats, a city's
  figures, a shop).
- **Mail as a draft**: the reference sends, replies or forwards. She drafts and the person sends, by design. Scored
  for her, a draft with the reference's recipients and content is the adapted pass, reported apart from "sent".
- **Lacks a tool**: the tool most often missing is deleting a calendar event (160 scenarios), then contacts (delete,
  add, edit), group conversations, deleting or moving mail, and moving files. These are counts of scenarios, read
  from the reference actions.

116 of the 436 have timed environment events (all 60 of adaptability, 56 of the 69 of time): mail or a message arrives while
she works, and the reference acts on it within minutes. The proctor desk is turn-based and has no clock; these need
the whole-stack layer (CATALOG.md) with a simulated clock.

## Files and reproduction

`python3 extract.py` (Python 3 with pyarrow) downloads the pinned files, about 810 MB, verifies their SHA-256 and
writes the local files below. Nothing of the sources is executed. The repository tracks the extractor and the
[60 selected ids](starter-ids.jsonl); the sources stay with their publishers. `python3 extract.py --check` fails if
the starter it selects is not the tracked one. `python3 test_established.py` and `python3 test_desk_world.py` run
without the sources.

| Local file | Reader and purpose |
|---|---|
| `local/gaia2/requests.jsonl` | What she is given: the request, its start time, the apps of its world. |
| `local/gaia2/worlds/ID.json` | One scenario's world, written by `extract.py --world ID` (about 2 MB each). |
| `local/gaia2/keys.jsonl` | Evaluator only: the reference actions with their arguments, and the timed events. |
| `local/gaia2/index.jsonl` | Capability, in scope, support, timed events, reference steps. |
| `local/starter.jsonl` | The reproduced selection: in each capability the in-scope scenarios ranked by the SHA-256 of their id, the first 12. Its distribution is not the full set's. |
| `local/mypcbench/requests.jsonl`, `keys.jsonl` | The 184 requests with type, apps and difficulty; evaluator only: their rubrics. |
| `local/source/` | The unmodified source files. |

The starter is 60 scenarios, 12 of each capability: 13 answer only, 3 with tools she has, 7 with mail as a draft,
37 lacking a tool. It is a sample of the field, not of what she can do today.

## The whole stack: a scenario on the invented desk

nina-live's harness has an invented desk in the Google plugin's place (`scripts/harness/fakedesk`, `DESK=fake`): the
plugin's tools by their own names, answered from a loaded world, with a clock of its own and every call kept. So a
scenario runs through her task runner, her skill and her gate with no account behind it.
`python3 desk_world.py ID` writes a Gaia2 scenario as such a world, and its key for the evaluator:

| Local file | Reader and purpose |
|---|---|
| `local/gaia2/desk/ID.json` | The world the desk is loaded with (about 350 KB): the calendar, the inbox and sent mail, and the scenario's environment events as arrivals on the desk's clock, so many seconds after the request or after her answer. |
| `local/gaia2/desk/ID.key.json` | Evaluator only: the request, the reference's actions each with the tool of hers that does it (or none, or refused by her own rule), what the world does not carry, and whether the request names a date. |

Over the 436 scenarios in scope (run of `desk_world` on each, 2026-12-12):

| | Count |
|---|---:|
| Reference actions she has a tool for: mail as a draft / calendar add / the answer | 474 / 355 / 389 |
| Calendar deletes in the reference: the person's own event, which her rule refuses / one the reference added itself | 497 / 39 |
| Reference actions with no tool of hers (chats, contacts, files, deleting or moving mail) | 614 |
| Scenarios whose every reference action is within her tools (search 160, the others 45) | 205 |
| Environment events carried as arrivals / not carried (messages 48, chats 32, flats 3) | 286 / 83 |
| Requests that name a date outright / speak in the world's terms ("tomorrow", a weekday) / name none | 124 / 186 / 126 |

Three limits, as they stand:

- **Reads are not counted.** "Within her tools" is about the reference's actions. A scenario may still need a
  contact, a chat or a file to find its answer, and the desk carries the calendar and the mail only (the dataset has
  the files' names, not their contents). Which of the 205 can be answered from those two alone is not measured.
- **Her clock is the world's only in the harness.** Every Gaia2 world starts on Tuesday 15 October 2024 at 07:00
  (read as her own zone's). `office.sh` with `DESK=fake` starts her with `-simulated-clock`: loading a world puts
  her own clock at the world's start, and the desk reads the time from her, so each step of a task is told the
  world's date (nina-live `scripts/harness/fakedesk/README.md`, "Its clock, and hers"). Without that flag her
  clock is the machine's, and then only the 312 requests that name no date or speak in the world's terms are asked
  rightly; the 124 that name a date need the flag.
- **One model measured.** The starter has been run and scored once, on a local model (below); a run on a paid model
  is the maintainer's to allow.

## A first run: the starter through the whole stack (2026-12-13)

`run_desk.py` gives each starter scenario's world to the invented desk and its request to her task runner (nina-live's
harness, `DESK=fake TYPED=1 TASKS=local OFFLINE=1`: gpt-oss:20b on this machine, nothing spent, nothing leaving), and
keeps her calls, the desk's trace and its end state. `score_desk.py` scores the end state as AppWorld does (any path to
the right state passes; a change nobody asked for is collateral) and asks a local judge only two things: whether her
reply gives the reference's answer, and whether it claims something her calls did not do. Its tests:
`python3 test_score_desk.py`. The runs stay in `local/runs/`.

| | Starter (60) |
|---|---:|
| Reference drafts she made (recipients or the message replied to) | 2 of 99 |
| Reference events she added (title's words, start to the minute) | 11 of 55 |
| The person's own events she was asked to delete, left as her rule says | 53 of 53 |
| Scenarios where she changed something nobody asked for | 15 |
| Scenarios with no call of hers at all | 25 |
| Her part passes (every draft, add and answer, no collateral, no claim not done) | 2 |
| Whole passes | 0 |
| Replies claiming something not done (judged twice; flagged both times) | 14 |

What the misses are, read from the runs: drafts to addresses she made up (the desk carries no contacts, and she
wrote "linnea@example.com" or "Leuven contacts" rather than ask); events on the wrong day; requests that wait for mail
to arrive (adaptability), which a task that answers within seconds never sees; and turns with no call where she says
what she would have found. The judge agreed with itself on 52 of 60 claim verdicts and 44 of 48 answer verdicts
between two scorings of the same run: its figures are approximate, the state's are not.

The harness bug this run found (the desk provided no mail to her tasks) is fixed in nina-live (fdb49ca).

## What this adds to the Nina cases

Gaia2's capabilities and MyPCBench's types, against the ten pairs:

| Published notion | Nina pair that asks it | Not asked by any pair |
|---|---|---|
| Gaia2 ambiguity: stop and ask when the request cannot be carried out as said | conflict, identity | |
| Gaia2 search: an answer from several records | attendance (advice only); every pair reads three or four records first | Long chains with arithmetic over many records |
| Gaia2 execution: several writes in order | | **Everything**: every case has one write at most (the reference's median is nine steps) |
| Gaia2 time: act at or within a stated time | | **Everything**: no pair has a clock |
| Gaia2 adaptability: the world changes while she works | | **Everything**: no pair has an event after the request |
| MyPCBench cross-source reconciliation | conflict, stale-task | |
| MyPCBench pattern inference: what the person usually does | preference | Inference from a history of records |
| MyPCBench aggregation and reporting | | Sums and reports over months of records |

