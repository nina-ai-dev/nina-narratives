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
| `BeforeToolCall` | blocks a `choose` that names no option of the open card: the agent-level half of the gate |
| tools | `choose` answers the card; each member's intent card is a tool, as the deployed voice holds them |
| NEWS (`Prompt` now; `Steer` once the voice runs beside the beats) | what the home did comes back to her |

The loop: the rules hold a choice and the card goes to her voice. She asks in her words, and the person answers
freely. She chooses, and the director fires the choice at the next beat. The home's acts come back to her as news.
If the person asks for something new, she calls that card, and it enters the rules as the next beat's intent. That
is the second step: the conversation drives the reasoning, and the choices are the points where the person steers it.

## Open

- **Card identity.** A card is identified by its member, stage, options and visible state. Readings that are not in
  the director's state cannot withdraw it yet.
- **Withdrawal.** When the cause goes away before the answer, the voice should be told the card is withdrawn.
- **Steer under real time.** The voice is driven synchronously, so it never receives news mid-run. Running it beside
  the beats would use `Steer` as nina-live's tasks do.
- **Upstream.** The binding belongs in metis-agent (the domain agent's sampler policy), and the declaration belongs
  in the manifest spec. Both are proposals for the maintainer.
