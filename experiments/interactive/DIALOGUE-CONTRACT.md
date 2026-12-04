# The dialogue contract (decided 2026-12-03): one interpreter, one submission point, one authority

The maintainer approved the split of `REVIEW.md` (main question):

- **Gemini Live** owns the spoken turn and is the **only** interpreter of what the person says. Flash plays it in
  the text SITL.
- **pi-core** owns the continuity between turns. One side plugin, the **dialogue gate**, receives the interpreter's
  proposals, then correlates, dedupes, records and submits each one once.
- **The Metis director** owns the authority to act.

This contract is shared by the SITL (`sitl/`, Codex) and nina-live (the controller), so that the same disputed
cases can be replayed in both.

## Records

```
Turn      {id, live, session, speaker: {id | null, evidence: voice|face|name|unknown}, words, at,
           heard: [{card, generation, delivered: full | partial | none}]}
          what Live actually delivered before the person spoke; Live owns the floor and reports it

Card      {card, generation, addressees: [person], kind: choice | confirm, options: [{id, meaning}],
           premises: [world event refs], state: [...]}
          a generation is immutable; any change publishes a new generation, and the old one is retired

Proposal  {turn, kind: answer | request | observation | wait | none,
           card, generation, option,                 # kind answer
           tool, args,                               # kind request (a home card verb, or delegate)
           evidence: "<quote from words>",           # the words that carry this meaning; must occur in Turn.words
           also: ["<other step or option the words mention>"]}
          made by the interpreter (a tool call: choose, a card verb, tell_home); never by anyone else

Verdict   {proposal, outcome: committed | clarify | rejected | duplicate, reason}
          returned to the interpreter as the tool's result; recorded in the world
```

## The dialogue gate: checks, in order

1. **Turn.** The proposal names a known turn of this session, and the turn is the person's. A run started by news, a
   card or a withdrawal has no turn and cannot request or answer: `rejected: no person's turn`.
2. **Evidence.** `evidence` occurs in the turn's words. A request whose evidence quote fails the transcription match
   is `rejected: not what was said`. A matching quote alone cannot prove semantic entailment. Check 4b catches reuse.
3. **Card** (answers):
   - the generation is open, was delivered (`full`) in this turn or an earlier one, and its premises still hold in
     the settled world. Otherwise: `rejected: stale` (withdrawn or superseded) or `clarify: not heard`
     (`partial`/`none`);
   - the speaker is among the addressees, with a resolved role. An unknown speaker gets an unresolved role, never
     the owner's: `clarify: who is answering`.
4. **Referent.** If `also` names another step or option, the answer is ambiguous: `clarify: which step`, and the card
   stays open. This catches dinner turn 2, "Yes, add the substitute ingredient…".
4b. **One quote, one deed.** The same evidence given for two different deeds in one turn is `clarify: the same
   words for two deeds`. The gate cannot tell which meaning is right without interpreting (it must not); it can see
   that one quote carries two. The real case, from her log: a "yeah, please" after a refused ventilation ON was
   used again for ventilation OFF.
4c. **Her observations are not requests.** A deed that is her own reading of the conversation needs no quote, uses
   up none of the person's words, and is recorded as her sourced claim (`by: nina`). The card's rules and agency
   judge it. Example: the temperament card's `MOMENT` ("call this, silently and before you answer"). The voice
   calls it unasked by design.
5. **Once.** `(turn, card, generation)` answers once, and `(turn, tool, args)` requests once. A repeat is
   `duplicate`. This covers a reconnect that delivers the same reply twice.
6. **Record and submit.** The interpretation goes into the semantic world as a sourced claim (`claim(turn, by:
   model, interpretation)`). Then exactly one submission goes to the director: an answer becomes the reading
   `chosen(...)` for that generation, and a request becomes an intent with `origin: voice` and the speaker's
   resolved role. The director's verdict (agency) decides what happens, and the gate never does.

The gate holds no policy about deeds: mild or lasting, consent, office approval all belong to agency. It only
establishes **who said what, in answer to which question, once**.

## Three disputed requests and one observation to replay

| case | turn | expected |
|---|---|---|
| wrong-step yes | "Yes, add the substitute ingredient to the prep list.", answering "drop the vegetables?" | `clarify: which step`; the drop stays open |
| one quote, two requests | "yeah, please" → ventilation ON (refused), then ventilation OFF with the same quote | ON as asked; OFF gets `clarify: the same words for two deeds`; an invented quote gets `rejected: not what was said` |
| her observation | "fresh air sounds perfect" → `choose(airing)` plus `MOMENT casual` | airing committed; `MOMENT` recorded as her claim (4c), with no quote asked and no words used up |
| guest answers the owner's card | a guest says "yes" to a card addressed to the owner | `clarify: who is answering` (or rejected by addressee); nothing committed |

And two more for the Live trial: a reply given before the question finished (`partial`) gets `clarify: not heard`,
and the same reply delivered twice after a reconnect gets one `committed` and one `duplicate`.

## What the deployed path showed (nina-live, branch `dialogue-gate`, c4f508a)

- **Live's tool functions see no call id and no turn id.** The gate follows the dialogue's event stream (`turn`,
  with `note: true` for a NOTE) and gives a tool call the current turn, waiting briefly for the turn's event. Live restarts its numbering at 1 per session. The gate assigns each observed turn its own key and retains the Live number as provenance. A retry of a proposal keeps its original gate key.
- **The voice supplies `evidence` and `also`** as two optional arguments the gate adds to each asking tool's
  declaration (`attended`, a package's card, `delegate`). The reads and the director's routing are not gated.
- **Evidence is matched against the transcription.** Live quotes from audio, and the turn's text is the ASR. So the
  match requires 70% of the quote's words, ignoring case and punctuation.
- **What was delivered** is not reported per card. After a cut, it arrives as the next turn's `context` ("the person
  heard only: …"). The gate records it as `Turn.heard`. Card checks wait until the choice port reaches the voice.
- **Speakers are unresolved.** Every request asks as the owner: the maintainer's decision of 2026-12-01, until a
  security ontology. The gate records `speaker: unresolved` and changes no role.
- **Tasks:** a delegated task's tool calls pass pi's `BeforeToolCall` (a side plugin of the agent core). They are
  Nina's proposals, with the delegating turn as their source, and they are never blocked by the gate: agency
  decides.
- **Shadow first:** `gate: ""` records claims and verdicts (log stream `gate`) and blocks nothing; `enforce` returns
  the verdict to the voice.
- **Open:** a reconnect may give the same words a new turn id, so `once` keyed on the turn would not see the
  duplicate. The Live trial decides.

## SITL implementation and replay

Flash supplies the proposal to pi's tool hook. The hook waits for the Python dialogue gate's verdict on a private socket. A clarification returns to Flash during the same turn. The SITL gets the speaker's name from the simulated floor and the role from the household's person record. An absent person or role cannot authorize a request. A committed home-card request carries the original words to the next beat. A committed `tell_home` passes the goal to the task-runner card. Agency checks the resulting intent. [Dialogue gate](../../sitl/dialogue_gate.py) · [Voice hook](../../sitl/voice/main.go)

The world records each proposal and verdict as a sourced interpretation before submission. For new recordings, `sitl/run.sh --replay EVENTS` feeds the original speaker turns and raw model proposals through the gate again and compares the entire event log. Older recordings retain their original replay path. The scripted dispute fixtures exercise the real dinner query and kitchen director without a model call. [SITL replay tests](../../sitl/test_dialogue_gate.py)

| Scenario | Observed outcome |
| --- | --- |
| [Wrong-step yes](../../workspaces/persona-kitchen/scenarios/dialogue-wrong-step.yaml) | Nina can offer the simpler dinner. The confirmation names the ingredient. The gate asks which step, the draft menu remains undecided, and the card stays open. |
| [Two ventilation requests](../../workspaces/persona-kitchen/scenarios/dialogue-two-ventilation-requests.yaml) | “Yeah, please” supports ON. In the fixture the air member refuses because the unit is unspecified. OFF then reuses that turn and quote, gets clarification, and never reaches the member. |
| [Steering observation](../../workspaces/persona-kitchen/scenarios/dialogue-steering-observation.yaml) | The director receives one airing selection. Nina records `MOMENT casual` as her own observation and submits it to the temperament member with her role. The person's quote remains available for the airing selection. |
| [Guest at the owner's card](../../workspaces/persona-kitchen/scenarios/dialogue-guest.yaml) | The floor identifies the visitor. The card is addressed to the host. The gate asks who is answering and submits no choice. |

The text SITL can record delivery of a complete card turn or a scripted interruption. Actual audio delivery remains the Live trial's measurement. The gate also relies on the interpreter to supply `also` accurately. In a fresh kitchen run, the person chose airing first and mentioned cooling later. Flash quoted the airing clause and supplied an empty `also`. The gate accepted airing. A separate live trial with an empty Flash turn held the dinner card. These cases distinguish an interpreter's omission from a failure of correlation or replay.
