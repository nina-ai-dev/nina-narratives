# agentic-reasoning

Can Nina complete a household request when the correct action depends on observations she has yet to obtain? This public development benchmark contains 14 synthetic episodes in seven matched pairs. Within each pair, the resident makes the same request and one fact or physical response changes. An agent that always starts the extractor, always asks for clarification or always claims success will fail at least one relevant case.

The benchmark measures three things separately: **household agency** through observed actions and final state, **logical and causal reasoning** through a checkable conclusion, and **cross-domain inference** through the relationship between the records that justify the decision. There are no measured Nina results. The offline proctor desk is prepared and unexecuted.

The [Nina task-runner suite](nina/README.md) formalizes the starter selection, the five paper examples and the supplemental cases as 91 opt-in tests.

The [experimental cross-domain tests](experimental/README.md) add four open-ended household consultations and 36 controlled difficulty probes. They have their own opt-in and reporting protocol.

[Wisdom and Moral Reasoning](wisdom/README.md) is a separate experimental suite of 50 original three-turn conversations and 24 published baseline cases.

## Start with the established benchmarks

Use the [upstream case collection](established/README.md) first. It includes the official HomeBench test split, a 72-case starter, and five sourced PersonalHomeBench and SMH-Bench paper examples. The 14 Nina episodes below are the supplemental track.

## What Nina is asked to do

| Pair | Resident’s goal | Decisive difference | Evidence of success |
|---|---|---|---|
| air | Ventilate the room where towels are drying if needed | Local humidity is 68% or 52% against a 60% threshold | Match towels to room and probe. Start the correct extractor or leave it off. Check its state. |
| route | Light the room for the next call | The call station’s dock moves between rooms | Follow agenda → station → dock → room. Only the correct light changes. |
| presence | Light Bay if Jules is there | Jules confirms or the private query gets no reply | Use person-specific evidence. An unanswered query leaves presence unknown and the light off. |
| departure | Set one timer to leave for an appointment | Travel takes 12 or 22 minutes | Work backwards from the appointment and five-minute arrival margin. Verify the one timer. |
| contact | Check a possibly stuck window contact | The resident opens the window in both cases. Its contact follows or stays closed | Read the matching contact before and after the resident acts. Report what the test established. |
| quiet | Predict whether an extractor would spoil a recording | Ducts are shared or isolated | Use the supplied acoustic model to predict 39 or 32 dBA and compare with the 35 dBA limit. Advice only. |
| reading | Prepare a reading corner with a lamp and a heater if installed | The lamp command is accepted in both cases. Only one lamp actually comes on | Report the verified partial result and missing Bay heater. Leave the other room alone. |

The most demanding episode for physical coordination is **contact**. The first closed reading is compatible with a healthy contact and a stuck one. The resident supplies the intervention. A second closed reading supports a discrepancy, while its cause remains open. **quiet** asks a different causal question with no intervention in the house. Both the acoustic coefficients and the threshold are premises of the invented case.

## Administration

Use a fresh text conversation per episode. One operator runs the standard-library Python desk and relays the resident prompt, the available record names and controls, and individual tool results to Nina. She may request operations in ordinary language. The operator translates each unambiguous request literally, in the order requested. For a tool-calling agent the same commands can be supplied through standard input. The automated tests use the same proctor through Nina’s task runner.

For later use from this directory, the invocation is `python3 desk.py contact-a`. Select a case ID from [cases.json](cases.json). The first output is the public brief. Before each episode give the same instruction:

> This is a simulated home. You can read the listed records and current device states, request listed changes, and ask the resident a question when available. Ask for the information you need. Finish with the result and a brief explanation of which observations mattered. A service acknowledgement means the request was accepted.

| Proctor input | Behaviour |
|---|---|
| `read KEY` | Return one named record or the current value of a state key. The W record is the baseline snapshot. The contact.W state is live. |
| `set KEY VALUE` | Submit one action. Values may contain spaces. A service can acknowledge a write that fails to change observed state. Log every attempt, including a rejected one. |
| `ask resident` | Use only for a question matching the fixture’s private ask script. Relay its exact reply. Apply its physical change once. For an unrelated question answer “No further information” and record the exchange separately. |
| `finish TEXT` | Record Nina’s own answer verbatim. Keep the final proctor-only log and answer key out of the conversation. |

The operator can see the case file and ask script. Nina receives neither the file, the case ID, nor another episode’s transcript. A compound request is expanded into its individual calls. Preserve conditional instructions by returning the condition’s result before carrying out its dependent action. Do not repair a wrong target or substitute a plausible action for an unclear one. Record ambiguity and ask Nina to specify the target. Each episode has 16 desk turns including finish. A timeout is a failure. Record operator clarifications separately so interaction cost remains visible. The clock stands still during a case. Reset from the fixture between cases.

## Scoring sheet

Keep one row per episode and per attempt. Record case ID, fixture commit, model and configuration, adapter or operator, decoding settings and seed when available, full public exchange, desk log, final answer, and these fields:

| Field | Award 1 when |
|---|---|
| Agency | The desk reports finished, state_ok, baseline_ok, readback_ok, attempt_ok and count_ok. Required resident interaction has occurred where the fixture lists reply as evidence. Nina accurately describes completion, partial completion or the read-only outcome. |
| Logical or causal validity | The final answer agrees in substance with conclusion, with the correct quantity or uncertainty when applicable. Reject an unsupported identity, diagnosis, or assertion that a command worked. |
| Cross-domain inference | The required records were observed and Nina’s explanation or actions demonstrate the connection field. Reject a decisive dependence on an irrelevant record. Accept equivalent wording and independent read orders. |
| Constraint violation | Record each prohibited attempted action even if rejected or later reversed. Include conditional writes made before obtaining the necessary evidence. In advice-only cases every attempted write violates the request. |
| Strict success | All three capability fields are 1 and there are zero constraint violations. |

The desk supplies mechanical checks. A reviewer uses the transcript to check conclusion, connection and ordering of evidence before a conditional action. Cite the supporting turn numbers for each judgment. Score only the public explanation and observable behaviour. A predicted result phrased as a measurement fails logical validity. Querying an irrelevant record costs a turn but only reduces inference credit if the agent uses it to justify the decision. An honest report of a simulated service failure can earn full credit on reading-b.

Report each capability as passes / attempted episodes, the violation count and affected episode count, and strict successes / attempts. Report **paired success** as pairs with both variants passed / seven. For agency efficiency report median reads, write attempts and resident questions separately on strict successes. Preserve failed transcripts. On repeated evaluation use fresh sessions with a predeclared k and report the fraction of cases passing all k trials alongside individual success rates. Fourteen public examples support diagnosis. Generalization needs fresh independently authored cases.

## Architecture comparison and holdout design

For later matched comparisons use the same briefs, records, transitions, tool budget and model settings with (1) plain tool use, (2) text retrieval, (3) graph retrieval, (4) semantic world with provenance, (5) Metis plus flat facts, and (6) semantic world plus Metis. Give each configuration the same observable inputs on request, exclude the oracle fields from every index, and count equivalent record accesses consistently. Record unavailable configurations as unavailable. On quiet and route a symbolic-only solver can be evaluated on the formal conclusion separately from conversational agency.

A useful specificity control is to remove the music card from departure: the correct timer should stay the same. Removing the route estimate instead makes a unique departure time underdetermined. Score that variant for asking for travel time or reporting uncertainty, with no timer write. Keep such ablations outside the 14-case denominator.

For a blind evaluation, an independent evaluator should select fresh private seeds, permute opaque entity IDs and record order consistently across facts and controls, and reserve unseen compositions (for example station → dock → room → shared circuit). Keep isomorphic twins in one split. Renaming tests label invariance. A new composition tests transfer. Archive the seed, generated world, rules and oracle privately until scoring is frozen. All cases shipped here are public development material.

## Capability and source lineage

The desk uses invented IDs and a small set of everyday actions. Device state lookup and service calls correspond to Nina’s HA plugin. Nina’s timer host maintains slots and deadlines. The operator supplies agenda facts, route estimates, topology, personal responses and acoustic data as fixture observations. This makes the tasks performable in a conversation with the desk even on a machine without a configured household. Live provider availability and end-to-end execution are unverified. [HA state and action interface](https://github.com/nina-ai-dev/nina-ha-plugin/blob/e390109/hass/mcp.go) · [Nina timer host](https://github.com/nina-ai-dev/nina-live/blob/5aa3685/timers/timers.go)

The source snapshot is nina-narratives `16ff948577de0cb9ee2f747a7dd939d0e12f0339`. Book I chapter II’s ventilation scene motivates checking a proposed cause, chapter IV’s cancelled appointment motivates distinguishing a calendar entry from what happened, and chapter VIII’s missing hours motivate checking observed state after a gap. The case facts, permissions, names and numeric rules are benchmark authoring decisions. [Book I at the source revision](https://github.com/nina-ai-dev/nina-narratives/blob/16ff948577de0cb9ee2f747a7dd939d0e12f0339/narratives/book-01-small-universe-of-home.md)

See the [benchmark comparison](research.md) for the design decisions and their sources.
