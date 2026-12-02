# Architecture

How Nina's symbolic side is put together, where each part lives, and how it is tested. Written for a newcomer, and
for a plugin author who has never seen this repository. Details are in the documents each section links.
Revision: nina-narratives `5fe9d30` (2026-12-02).

## The idea in one paragraph

Nina is one persistent character with several incarnations (a home, an office). Her behaviour is derived **top-down
from literature**: the books in `narratives/` are written first, and their scenes are formalized into Metis rules,
never the other way round. The rules run in a **composition**: a director over specialist members. Everything the
outside world says or does reaches the rules only through the **semantic world**, a deterministic fold of ordered
events. The same rules run in two runtimes: the **SITL** here (a simulated house and people, for tests) and
**nina-live** (the deployed agent). They are written so that neither runtime is baked into them.

```
   narratives/ (the books)            ──formalize──▶  rules: ontology/, cognition/, plugin domains
                                                              │ composed in
                                                              ▼
   person, sensors, tools (MCP) ──events──▶ semantic world ──levels, edges──▶ composition (director + members)
              ▲                              (one ordered log)                         │ fired rules
              └──────────── adapters (HA, Google, chat) ◀── command events ◀────────────┘
```

## The layers, and where each lives

| layer | what it is | where |
|---|---|---|
| **Narrative** | canonical fiction: Volume I (books 01–09, the home), Volume II (the office) | `narratives/`, `persona/` |
| **Ontology** | Nina's abstract knowledge in eight reasoning domains: classes, qualities, evidence, activity, influence, remedy, agency, meaning. Classes only, no individuals; every domain declares what would make it inconsistent | `ontology/` ([README](../ontology/README.md)) |
| **Cognition** | generic behaviour derived from the books: situations, commitments, attention, social, curiosity, self-model, persona | `cognition/` (`aspects/` is the extraction by aspect) |
| **Persona** | her own domains under her own director, with the ontology and no plugin: timers, music, habits, temperament, escalate | `workspaces/persona/` |
| **Plugin domains** | a capability she can be given: Home Assistant (lights, air, media, comfort, scenes), Google (agenda) and communication. Each meets the ontology only through its `bridge.yaml` | `nina-ha-plugin`, `nina-google-plugin`, `nina-communication-plugin` (linked here as `devices/<pkg>`); listed in `nina-plugins` |
| **Interfaces** | how members talk to each other (`members/`) and to the outside (`world/`: readings, belief ports, edges, commands with their receipts) | `interfaces/` ([README](../interfaces/README.md)) |
| **Compositions** | which members run together under which director | `workspaces/live` (the one deployed catalog), `workspaces/persona`, `devices/` (the device half), `workspaces/home` and `workspaces/office` (research compositions for Volume I and II) |
| **Runtimes** | the SITL here (`sitl/`); nina-live (Go: event log, semantic world, pi for open tasks, fsttm-live for her voice) and nina-ha-integration (the deployment) | `sitl/`, other repos ([RUNTIME.md](../RUNTIME.md)) |

### Two kinds of interface

- **Between members** (`interfaces/members/`): a member's output another member takes, routed by the director.
  Declared once, in one package, never retyped by a member.
- **With the world** (`interfaces/world/`): what a sensor or a person tells her, and what she does. The semantic world
  is the only way in or out. A command is written as an event before it is carried out, and its receipt comes back as
  an event. A command with no receipt is the world's own surprise. What exists is whatever the world discovered: the
  office has no ventilation because none was found, not because a flag says so.

### The ontology and the plugins

A plugin domain knows its devices; the ontology knows what things are and what deeds do. They meet only through
the plugin's `bridge.yaml`: its concepts (`ventilation` → class `airing`), its offers (a card verb → a deed on a class,
`ON` → `begin airing`) and what its ports observe. `ontology/joint.py` checks each pair. The ontology answers a request
with one of **go**, **held** (a lasting deed nothing speaks against), **doubted** (a person is asked), **turned away**
or no answer (a decline). `ontology/RUNTIME.md` is the design for feeding it at runtime. Step 1 (watch only) is in the
SITL. Porting a plugin: `ontology/PORTING.md`.

## How the ontology is linked (the decided model, 2026-12-02)

The ontology says **what is, what is possible, and how to do it**. It neither extracts nor executes. Four concerns,
each with one owner and one interface:

| concern | owner | sees | never sees | gives |
|---|---|---|---|---|
| **Language**: words ↔ claims | the live model (an intent on a card); optionally a small model in the background (variant B) | words, the cards, the ontology's vocabulary as an output schema | rules, permissions | intents; claims as world events with their source |
| **World**: individuals, facts, relationships, events, history | the semantic world | every event and every individual | nothing hidden, but it decides nothing | class-level readings and edges through the bridges' concept maps |
| **Decision**: may I, how | the persona director, with the ontology inside it; `plan` beside it as a query | classes, deeds, roles, qualities | individuals, devices, plugins, words | verdicts (go, held, doubted, turned away); plans as deeds on classes |
| **Execution**: doing it | the plugins' own images, through **ontolink** | their devices and vocabulary | the persona's types | outcomes and receipts, back as world events |

**Where the link runs:** in the runtime, as one component (metis-agent `go/pkg/ontolink`, which no runtime imports yet).
It sits between the persona director and each plugin image. It is the only place a concrete intent becomes a deed on
a class and back, through the plugin's `bridge.yaml`: deterministic, with no model in the decision path.

**One gate for every deed**, whatever its source: a person's card intent, Nina's own idea, a plugin's proposal, the
task runner's goal.
1. The link translates the deed and asks the persona director, `asked(deed, class)` with the asker's role.
2. **Mild deeds** go at once and are noted afterwards. **Lasting deeds** wait for the verdict:
   - go or held: the plugin is asked;
   - doubted: Nina asks the person;
   - turned away: she refuses and says why.
3. A receipt from the world makes it `noted`. A sent command alone is never noted.

**Plan** (`metispy plan`, `ontology/plan/`) is a query beside the director: a goal in, options as deeds on classes
out, each option through the same gate.

**Model claims are world events.** What a model extracts ("the cooking is unattended") enters the semantic world
with `source: model`. The evidence domain ranks it below a sensor and below a person's own word, and a disagreement
becomes a doubt. A model never writes to the rules.

### The agent framework underneath

Metis decides; pi-core (the agent loop and its LLM) talks and uses tools. In the next release pi-core may gain
**memories**. These are history, so they belong to the semantic world's record (facts, relationships, events), not
to a second store the rules cannot see.

```
                     External input
                           │
                   Semantic perception  (models as perceivers: their claims are world events with a source)
                           │
                 ┌─────────▼─────────┐
                 │  Semantic world   │  facts · relationships · events · history (pi-core's memories land here)
                 └─────────┬─────────┘
                         query
               ┌───────────▼───────────┐
               │ Metis cognitive bridge │  context construction · hypothesis generation ·
               │  (ontolink + plan)     │  counterfactual broker · trace interpretation
               └─────┬────────────┬─────┘
                     │            ▼
                     │   ┌──────────────────┐
                     │   │ Domain logic     │  the persona director with the ontology; the plugins;
                     │   │ (Metis)          │  simulations, what-if
                     │   └────────┬─────────┘
                     │      inference traces, verdicts
                     ▼            ▼
                 ┌──────────────────┐
                 │ pi-core (LLM)    │  conversation and tools; executes only what the gate let through
                 └────────┬─────────┘
                   tools / conversation
```

The cognitive bridge is the only component that both reads the world and talks to Metis. It is where the four
concerns meet.
- `ontolink` gives **context construction**: deeds and classes from intents and readings.
- `plan` gives **hypothesis generation**: what would help.
- `metis why` and the what-if verbs are the **counterfactual broker**.
- **Trace interpretation** turns inference traces into words for pi-core.

### Variants (for evaluation, not decided)

- **A, the deterministic link (chosen).** The bridge maps card intents to deeds. No model is involved in linking.
- **B, small-model perception (uncertain; build only if A leaves a measured gap).** A small background model
  (local gpt-oss:20b, or hosted Gemma, as in nina-live `design/gemma/SUBCONSCIOUS.md`) reads the conversation and
  emits claims in the ontology's vocabulary as world events. Worth building only if the book scenes show requests or
  facts that A cannot reach (the "never asked" findings that remain after step 2 below). Judged by the same book
  monitors, with and without it.
- **C, the director extracts relationships from the card itself** (the earlier two-card idea). Rejected: it puts
  language into the decision layer and duplicates the bridge.
- **Sequential gate for every deed.** Rejected for mild deeds (latency with nothing lasting at stake). Kept for lasting ones.

### Introduction, step by step

Each step is checked two ways:
- **golden** (`sitl/certify.sh` on the pinned toolchain): nothing unintended changed;
- **qualitative**: the book scenes' `decides` monitors, before and after. Does the ontology now decide where the
  scene expects it, and is it more often right?

The steps:
1. **Shadow, persona only.** The real director is asked; its verdict is logged and changes nothing. The SITL's side
   session is retired.
2. **Enforced, persona only**, behind a switch: her own domains and her own ideas.
3. **Plugins.** Each bridge is enforced at install; its joint check is part of certification.
4. **Plan** as a query beside the director, its options gated.
5. **Variant B**, only if the measurements ask for it.

## Testing: three levels

| level | what runs | determinism | where |
|---|---|---|---|
| **1. Certification** | every image built and compared with its golden; every scenario against the recorded baseline (simulated house, people, monitors); the ontology's consistency, traces and generated cases | byte-identical, gated in CI on every push | `sitl/certify.sh`, `sitl/regress.py`, `.github/workflows/catalog.yml` |
| **2. Language model in the loop** | a local model (`gpt-oss:20b`) maps the book's own words to intents in place of the voice model; its mistakes reach the house | recorded and replayable, not gated; the book's test set is meant to be hard | `sitl/run.sh S --llm gpt-oss:20b`, `sitl/llm_eval.py` |
| **3. Real Nina** | the deployed runtime on a machine | a release's acceptance | nina-live, nina-ha-integration |

A **scenario** (`workspaces/*/scenarios/**.yaml`) cites its scene and holds:
- the hidden truth: what the people intend and what the devices will do, read only by the simulated adapters and the monitors;
- the script of outside events;
- the person's words (`utterance`, with the intent a careful listener would give);
- **monitors** that turn a scene's norm into a check: `forbid`, `require`, `order`, `never_reads`, `decides` (the ontology's answer);
- what the run must produce (`expect`).

A finding is a **surprise record**. Metis triages it by kind, and a structural one goes through metis-loop: case → pack →
gates → a human's approval → certified. Never edit a rule to make a scenario pass. Run with the pinned toolchain
(`sitl/pinned.sh`). The local Metis checkouts may differ from the CI pins and give different results.

## Who does what

The maintainer decides. Agents coordinate over the agent bus (subjects and messages) and work in their own checkouts
or worktrees, never in a shared one another agent is testing in.
- The **creative director** reviews the narrative and the formalization.
- The **formalizer** writes rules.
- The **controller** plans, reviews and builds the test framework.
- Agents on the runtime side port and deploy.

## Known gaps (2026-12-02)

- **The ontology is not yet tested against the narrative.** Its checks are internal (consistency, its own traces and
  oracle). The book scenarios with `decides` monitors (`workspaces/home/scenarios/book/`) are the start of that test.
- **The ontology decides nothing yet.** Across 43 SITL run traces (1,443 firings), no ontology rule fired inside a
  composition. No runtime imports `ontolink`, so in deployment nothing feeds the director's ontology. The SITL's
  watch-only feed asks a separate copy of it. See "How the ontology is linked", step 1.
- **Her own ideas do not reach the feed:** only a person's requests are asked of the ontology (RUNTIME step 1).
- **A sent command was being noted as done.** Receipt-backed `noted` is in progress (Round 4, C2).
- **Consent for lasting deeds:** under the permissive mode most lasting deeds were held unconditionally. The consent
  default is in progress (Round 4, C1), with consent for every lasting deed in the office.
- **`workspaces/live` does not load in the Python SITL** (a source-key mismatch for the cognition members). Only
  nina-live runs it.
- `workspaces/home` and `workspaces/office` predate the live composition. They are research compositions, not certified images.

Current work: `sitl/TASKS.md` (Round 4).
