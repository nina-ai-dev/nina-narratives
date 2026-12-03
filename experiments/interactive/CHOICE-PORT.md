# EXPERIMENTAL: the choice port, a runtime capability

Status: an experiment on branch `experiment/interactive-dialogue` (2026-12-03). It is a proposal, not a decided design.
Nothing upstream (metis-lang, metispy, metis-agent) or in nina-live is changed.

## What the language has today

- **`#interactive <stage>` is a case directive, not a port.** The spec (00 §directives) lists it with `init`,
  `steps`, `query`: one case-manifest line, read by `metisc --run` and the REPL. The enabled events go to stderr and
  the selection comes from stdin. The program key is byte-identical with or without it. A runtime (metis-agent's
  Live) never sees it and samples every choice.
- **Spec 10 calls it CHOICE surgery.** Forcing a ⊕ site instead of sampling it is conditioning, not sampling. Forced
  choices are excluded from the trace's likelihood. The same spec recommends "no runtime port yet", for
  counterfactual inference (the exact filter explodes), not for interaction.
- **The weight port (`@w`) is the only port a host binds.** Belief groups (spec 16) are declared in the member's
  manifest over a weight port. A choice port would be the first port whose other end is a **person**.

So a runtime choice port is new. It should not be the REPL's directive carried into the runtime, because the
directive belongs to a case and a session.

## The proposal

1. **The member declares its choices, beside its manifest and outside the image.** `<member>/choices.yaml`:
   ```yaml
   port: choice
   stages:
     price_remedies:
       rules: [choose_remedy]     # the choice; the stage's housekeeping is never asked
       when_isolated: sample      # sample | refuse
   ```
   The program and its key do not change. The same member runs everywhere, and only the binding differs.
2. **The runtime declares whether it can bind a choice port.** It can when it reaches a person: a voice, a screen,
   or a simulated person in the SITL. Isolated runtimes cannot: goldens, certification, batch and unattended runs,
   a director running with nobody to ask.
3. **Linking:**
   - **interactive runtime:** the port is bound. In a declared stage, when the declared rules are enabled, the
     member holds its beat, and the menu becomes a card (the state it is about, the question, the options).
   - **isolated runtime with `when_isolated: sample`:** the port is unbound. The choice is drawn by weight, as Live
     does today, and the run records it.
   - **isolated runtime with `when_isolated: refuse`:** the composition does not link. This is for a choice that
     must never be made without a person (a lasting deed that needs fresh consent, for instance).
4. **The answer is an event of the menu, fired one beat later.** It is kind `interactive` in the trace:
   conditioning, as spec 10 has it. Replay consumes the recorded answer and never asks again (Codex's 977824b).
   The gate is not bypassed: the menu holds only what her rules enabled.

## Built in the SITL

- `sitl/interact.py`: `declared` reads the declaration, `bind` links it to a runtime (`interactive`, `replay`,
  `isolated`), and `Port` holds the choice and fires the answer. Tests are in `sitl/test_interact.py`.
- `workspaces/persona-kitchen/domains/director/choices.yaml` declares the director's remedy choice.
- `hot-kitchen-card` runs in an interactive runtime: the port is bound, a card goes out at beat 11, and airing fires
  at 12. `hot-kitchen-isolated` is the same scenario in an isolated runtime: the port is unbound and the director
  draws cooling at beat 11. The other kitchen scenarios, all isolated, run byte-identical with and without the
  declaration, apart from the record of the unbound port.

## The voice loop (the port's other end)

`sitl/voice` is Nina's voice as a **pi-core agent** (sky-valley/pi, the agent core nina-live's System 2 runs on). It
is wired through pi's own mechanisms, as nina-live's tasks are wired to Metis's second loop:

| pi mechanism | its use |
|---|---|
| `TransformContext` | HOME now (the home's lines and the open card) goes in front of every request, replaced each time |
| `BeforeToolCall` | ties `choose` to a reply to the open card and blocks home card tools in runs started by news, an offer, or withdrawal |
| tools | `choose` answers the card; each member's intent card is a tool, as the deployed voice holds them |
| NEWS (`Prompt` now; `Steer` once the voice runs beside the beats) | what the home did comes back to her |

The loop: the rules hold a choice and the card goes to her voice. She asks in her words, and the person answers
freely. She chooses, and the director fires the choice at the next beat. The home's acts come back to her as news.
If the person asks for something new, she calls that card, and it enters the rules as the next beat's intent. That
is the second step: the conversation drives the reasoning, and the choices are the points where the person steers it.

## Holding freezes the member: the asynchronous choice

Codex's critique of the first port found it. While a stage is held, the director's whole pipeline waits: no verdict,
no proposal, no timing rule runs until the person answers. The REPL can hold, because a Ceptre story waits for its
reader. A runtime cannot hold, because the home goes on.

So the port has two modes (`mode:` in `choices.yaml`):

| mode | the program | the person's answer | while the person thinks |
|---|---|---|---|
| `hold` | the stage's choice is held; the member is quiet | the chosen event, fired at the next beat (kind `interactive`) | the member is frozen |
| `async` | the choice is **offered**: `offered(E, K, Q, L)` for the quality and level (`async/offer.llp`), and the director goes on | a **reading**, `chosen(E, K, Q, L)`; `take_choice` makes it `remedy_selected`, then her idea, agency's gate, `propose` | her rules go on; `withdraw_offer` retracts an offer whose quality has changed |

In async mode the runtime does three things:
- it asserts `person_chooses` when it binds the port, so the program knows a person can be asked;
- it masks `choose_remedy` (choice surgery as a mask, spec 10);
- it keeps the cards: new offers become a card, `chosen` is asserted on an answer, and a withdrawn cause closes its
  card. The answer is an input like consent (G5), not a forced event. Replay is replay of readings.

`async/offer.llp` adds rules to the existing stages (`price_remedies`, `act`) and leaves the ontology core unchanged.
A rule first projects the active cause to its quality and level. The option rules use this narrow scope, with
static guards that bound their grounding.

## Steering: talking while the home thinks

The voice runs beside the beats (`voice.concurrent`). When the person speaks, her run starts, and the beat goes on.
A card or news that the director produces during that beat reaches the run through pi's `Steer`: after the current
turn, before the next request. At the beat's end the run is collected. A steered message that arrives after the
run's last poll is counted as `leftover`, cleared, and the card is asked on its own. The race is real.

## Stories

| story | what it shows |
|---|---|
| `voice-hot-kitchen` | hold mode: the card through her voice; free speech chooses; "you'll have to open it yourself"; a jazz wish goes through the music card and her gate |
| `voice-hot-kitchen-async-withdraw` | "give me a minute": the offer waits while the director goes on; the room cools; her rules withdraw it; "never mind" |
| `hot-kitchen-async-ended` | the hob goes off while the temperature stays high; the cooking receipt withdraws the offer |
| `voice-hot-kitchen-async-later` | "give me a minute", then three beats later "just open a window": the open card is answered |
| `voice-hot-kitchen-steer` | a question and a card in one breath: the card steered into her answer |
| `plan-voice-simple`, `plan-voice-change` (Codex) | the dinner plan built together over 7–8 cards and more than 20 spoken turns, the plan state on every card |

## The voice's mistakes (kept, as found)

- She promises before the home acts ("I'll get the windows open"). The news corrects her.
- She read "give me a minute" as a timer request. The prompt now says that waiting is not a request.
- She passed a question to the home. The prompt now says that a question is not a wish.
- She called the temperament card unasked (`MOMENT casual`) after “fresh air sounds perfect.” That call came
  from the `hear` run that handled the person's words. The run-origin hook permits home calls in that run, so
  this case still needs a check on what the person asked for.
- A small model reading her words for an intent invented domains. Her own card calls fixed that.
- At temperature 0 she once gave an empty reply.

## Open

- **Card identity.** Async cards have a fresh ID for each publication. Readings that the director and host have
  yet to receive cannot withdraw a card.
- **Withdrawal covers the indoor reading and local end receipts.** A change in outside conditions or a cause
  that the director has yet to hear ended can still leave an offer open.
- **Unasked acts.** The `BeforeToolCall` hook blocks home-card calls in runs the person did not start: news,
  withdrawals and cards (02a9ede). In a run the person started, a misread request still reaches the home
  (`MOMENT casual` in the steering story). There, her ontology's gate is the only guard.
- **Steer depends on timing.** Whether a card lands in her run depends on how long she talks. Deployment needs the
  same leftover rule.
- **Hold or async per choice?** `hold` suits a story or a planning session, where the person is the pace. `async`
  suits the home.
- **Upstream.** The binding belongs in metis-agent (the domain agent's sampler policy), and the declaration belongs
  in the manifest spec. Both are proposals for the maintainer.

## Asynchronous remedy offers

The async director offers each deed with the quality and level it addresses. Occurrences explaining the same reading
can share a card. Airing offered for high temperature and airing offered for low freshness belong to separate cards.
A card publishes a fixed option set with a fresh ID. A reply names that card and one of its options. The host checks
the current settled reading before handing over the reply. The rules remove invalidated offers before their
quiescent `take_choice` can accept a reply. The accepted deed becomes `remedy_selected`, then `idea`, then goes
through normal agency. Any unused reply is removed at the end of the director tick.

At `ea04236`, independent `offered(E,K)` and `offer_cause(Q,L)` counts could attach several unrelated options to
the first cause. A late reply could match multiple cards with the same deed. Grouped offers now have one scope in
the rule state, and closing a card removes only its scope. The voice can have one published card at a time; other
offers can wait without holding the director.

SITL replay keeps the original runtime binding. It feeds back recorded cards, spoken replies, withdrawal and news
responses, and any forwarded requests in their original order. It runs the rules with those inputs, without a new
model call. The late-reply control recorded the offer at beat 11 and executed `take_choice`, `offer_remedy` and
agency's `own` at beat 14. A second control tried the old card on the withdrawal beat and again one beat later.
Both attempts were refused. Both logs replayed byte-for-byte. The steered-card run also replayed, and the card
needed a new spoken answer after it appeared. The kitchen composition can propose airing; it has no ventilation member. [Original late-answer story](stories/voice-hot-kitchen-async-later.md) ·
[Original withdrawal story](stories/voice-hot-kitchen-async-withdraw.md)

The kitchen bridge reports `noted(end,cooking)` after STOP. The activity rule consumes it to finish the
occurrence. The async director receives an independent reading from the same receipt and withdraws the
local occurrence's support before taking an answer. If another cause still supports an option, it can open
on a fresh card. In `hot-kitchen-async-ended` the kitchen stopped at beat 15, the card withdrew at beat 16,
and the temperature never left high after beat 11. The recorded run replayed exactly.

The experiment still needs explicit invalidation for other premises such as the outside air. This is SITL
replay; a native trace would also need the choice-port binding and its inputs.
