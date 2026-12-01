# Integration test plan: the ontology in Nina

For nina-lead (owner of the tests and, from 2026-12-01, of the code). Each level has an entry condition, what is
run, and what passing means. A level is not started until the one before it passes. Nothing here touches Pascal.

## Level 0: the knowledge (exists)
`ontology/check.py`, `ontology/gen.py`. Pass: no flaw, every bad row caught, generated cases 0 wrong (or each wrong
one filed with its cause). Add: the same for every bridge (`ReadBridge` over all of them, and one faulty variant
per kind of refusal).

## Level 1: the rules, one program (exists)
`ontology/pysim.py`: traces by domain and composed, three seeds. Add for each new rule or row a trace and its
silent counterpart. Pass: all, seeds agreeing.

## Level 2: a plugin and the ontology, two programs
`joint.py`, generalised to any bridge. For each ported domain: every offered verb once as each role that may and
may not ask it; each report; one "evening" that uses every verb. Pass: the expected conclusions, and the domain's
image hash unchanged by its bridge.

## Level 3: the link, real images
`pkg/ontolink` tests against the home image and each plugin's own image. To add:
- the four not carried over from portlink: a plugin removed and installed again; a member restored after a failed
  beat; a plugin host that panics; a plugin that does not settle;
- for every ported device domain: `sent`, then `Confirmed`; `sent`, then nothing; `sent`, then `expired`, then a
  late reading (nothing noted, and the journal says so);
- two verbs for one deed: her proposal reaches the verb its `where:` names;
- a yes: to the right ticket, to another, late, by somebody who may not, twice, after the state changed.
Pass: all, also with `-race`.

## Level 4: one question to the real director
Entry: nina-lead's three findings on `Question` are fixed (see the subject, note of claudia after this plan).
- Q1 to Q5 from `~/repo/redesign/review-kitchen/live-director`, made permanent in metis-agent.
- State: after any question the director's whole state is as before, plus the ontology's own memory.
- Failure: an error reply, a missing director, a beat that does not finish, a retraction that fails: each is an
  error from `Question`, and `ontolink` fails the act (never "unmarked").
- Routing: a question while an arrival waits; while a detour is open; between a forward and its idle. Routing
  ends as it would have without the question.
- **The same questions, four runtimes.** One file of questions and expected answers, run through metisc `--run`,
  the metis shell, the Go runtime (`MemberDirector`), and Python's Live. Pass: the same answer everywhere. This is
  the only guard against the SITL and the deployment disagreeing.
- Replay: a run with questions replays to the same hashes.

## Level 5: the simulated home (SITL)
Every step of RUNTIME.md 1.7 has its own switch; for each, in this order:
1. **Off:** the baseline scenarios the same. (Today only 1 of the 37 runs a director that includes the ontology:
   first make every home and live scenario use one, and re-baseline once, reading the diff.)
2. **On, watching only:** acts, commands, findings and world hash the same as off; the trace shows the questions.
3. **On, deciding:** onto-01 to onto-10 (RUNTIME.md 2), each with its counterpart; then one scenario for each
   ported domain where her proposal reaches it.
4. **Faults**, each with a control: the director errors in a beat; the world's feed is down (no `level_is`: she
   must not propose airing); a device never confirms; the same reading twice; two questions due in one beat (queued,
   both answered); a restart in the middle of a wait and of a doubted request (the snapshot has `going`; the yes
   has expired); a plugin removed while its procedure is under way.
5. **Monitors:** a command the trace cannot tie to a request or a `propose`; a `propose` with neither a command
   nor a refusal; a `noted` with no confirming reading; a deed carried out after a `doubt` with no yes.
Pass: no finding outside the expected ones; every new scenario's trace read by a person or by claudia before it
enters the baseline.

## Level 6: the real model
A plan to the user first, with the number of calls (the key is on the free tier).
- Golden: the existing 26 scenarios unchanged; plus onto-01, 05, 06 and 07 spoken. Pass: no golden scenario lost.
- The impossible catalog: a measure, not acceptance. Compare with the report's Baseline (78% of checks, 66 goals of
  170 runs). Report by source and by the holdout, and list every scenario that moved by more than one check.

## Level 7: before anything is deployed
The user decides. Bring: the certificate, the levels' results, the images' hashes, what changed in what Nina may do
by herself (every `propose` she can now make, listed from the image), and how to switch each step off.

## What to record for every run
The commits of nina-narratives, metis-agent, metis-lang and metis-worlds; the images' hashes; seeds; the switches;
for a failure, the smallest trace that shows it and its control.
