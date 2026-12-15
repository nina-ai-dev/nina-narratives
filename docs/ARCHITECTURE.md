# Architecture

> **Historical document.** This records the December 2 catalog design. The [current architecture](../README.md) supersedes its implementation status.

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
| **Plugin domains** | a capability she can be given: Home Assistant (lights, air, media, comfort, scenes), Google (agenda) and communication. Each meets the ontology only through its port (`port.llp`) | `nina-ha-plugin`, `nina-google-plugin`, `nina-communication-plugin` (linked here as `devices/<pkg>`); listed in `nina-plugins` |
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
the plugin's `port.llp`, checked by the compiler: its concepts (`ventilation` → class `airing`), its offers (a card verb → a deed on a class,
`ON` → `begin airing`) and what its ports observe. `ontology/joint.py` checks each pair. The ontology answers a request
with one of **go**, **held** (a lasting deed nothing speaks against), **doubted** (a person is asked), **turned away**
or no answer (a decline). `ontology/RUNTIME.md` is the design for feeding it at runtime. Step 1 (watch only) is in the
SITL. Porting a plugin: `ontology/PORTING.md`.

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
- **Her own ideas do not reach the feed:** only a person's requests are asked of the ontology (RUNTIME step 1).
- **A sent command was being noted as done.** Receipt-backed `noted` is in progress (Round 4, C2).
- **Consent for lasting deeds:** under the permissive mode most lasting deeds were held unconditionally. The consent
  default is in progress (Round 4, C1), with consent for every lasting deed in the office.
- **`workspaces/live` does not load in the Python SITL** (a source-key mismatch for the cognition members). Only
  nina-live runs it.
- `workspaces/home` and `workspaces/office` predate the live composition. They are research compositions, not certified images.

Current work: `sitl/TASKS.md` (Round 4).
