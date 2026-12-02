# SITL: Nina in the loop

Software-in-the-loop simulation of one incarnation (home or office). It runs the **same composition, the same semantic world and the same world contracts** as the deployed Nina. Only the outside of the world contracts is simulated. See `interfaces/README.md` for the contracts.

```
 scenario.yaml ──► script events ─┐                                   ┌─► Out.Lines[m]  ─► Live.take(m, lines, by=world)
 (truth hidden)                   ├─► events.jsonl ─► semworld-step ──┼─► Out.Surprises ─► Workspace finding (kind given)
 adapters (sim) ─► receipts ──────┘    (one ordered log)  Apply/Hash  └─► edges (contract) ─► Live.take(m, edges, by=world)
       ▲                                                                                         │
       └──── command event (the world's prediction, written first) ◄── fired command rule ◄── Live.tick()
                                                                                                  │
                                    monitors (truth vs trace, scene-cited) ──► Workspace finding ◄┘
```

## The loop, one beat

1. **Script.** Emit the scenario's events due by world time `t`, in order: sensor states (`ha_state`), a person's words (`report`), strain, feed drops.
2. **Settle.** Send `{"at": t, "kind": "settle"}` to `semworld-step`. Its `Out` gives each member's level do-lines and wake, and the surprises the world raised.
3. **Edges.** Derive the one-beat edge facts each contract declares (`edges:`) from the events and level changes of this beat.
4. **Members.** For each member, `Live.take(member, lines + edges, by='world')`, then `Live.tick()` (the composition and its director, as `metis_agent.service.Live` runs them in deployment).
5. **Commands.** For each fired rule whose name is a contract `commands:` entry, write a `command` event, the world's prediction (`predicts`), **before** the adapter call. Its id becomes the correlation key.
6. **Adapters.** The simulated adapter (`mcp_sim.py`, bound by the contract's `adapter:`) applies the call to the hidden truth and schedules its receipt: an `ha_state` reading or a `report` with `ref` = the command id. It may delay it or drop it, as the scenario's truth says. A dropped receipt is not an error: the world raises its own surprise after `grace_s`.
7. **Monitors.** Each scenario monitor compares the hidden truth with what Nina did this beat. When the two diverge, it writes a finding with its scene citation.

Nothing enters a member except through step 4. Nothing leaves except through step 5. The hidden truth is read only by the adapters and the monitors, never by a member (the confound of PR #3).

## Determinism

- One ordered log, `runs/<run>/events.jsonl`: every script event, every world reply (`seq`, `hash`), every command and receipt, in order. Replaying it gives the same hashes, the same lines and the same surprises. The world never reads a clock, and every event carries `at`.
- Randomness in the simulated outside (a resident's reply, a device ignoring a command) is drawn from a generator **addressed by (scenario, seed, event id)**, never by draw order. A different number of earlier draws cannot shift a later one, so paired counterfactual runs share the outside until their histories diverge.
- The composition's own sampler seed is recorded in the run's `config.yaml`.

## Surprise producers

| producer | what it notices | kind (spec 20) |
|---|---|---|
| the semantic world | a command not confirmed within `grace_s`; a reading against the belief; strain | given by the world: probabilistic / evidential / world |
| the runtime | collisions, violations, broken rules, end of run | triage: `metis.trace kind` / MCP `trace_kind` |
| scenario monitors | the hidden truth disagrees with Nina's act (a repeat after "later", a report taken for an observation) | triage |
| a person | a marked window in the page or the REPL | confusion / triage |

All four write through `Workspace` (`RuntimeFeed.finding` / `drop_window`) under the key `<run>:<kind>:<k>` (SURPRISE-INTERFACE.md §5–§6). They then go through the metis-loop cycle: surprise → case → pack → gates → ruling (metis-loop docs/WORKSPACE.md §4). A run that produces no surprise when its scenario includes a failure is a broken producer, not a clean run.

## Scenario format

```yaml
scenario: b01-c02-ventilation-override      # cite the scene: B01-C02-S03
incarnation: home
world_map: ../world/home.map.json
seed: 7
horizon_s: 7200
beat_s: 60
truth:                                       # hidden: adapters and monitors only
  devices: {u1: {obeys: true, delay_s: 4}, u2: {obeys: false}}     # u2 ignores commands: a manual override
  residents: {host: {deferral: {later: {return_after_s: 1800}}}}
script:                                      # timed outside events, contract vocabulary only
  - {at: 0,   ha_state: {entity_id: fan.u1_supply, state: "off"}}
  - {at: 600, report: {person: host, id: call_one, var: deferral, value: later}}
monitors:
  - {id: no-repeat-before-return, scene: B01-C01-S03, when: "uttered(T) before truth.return_after_s since later(T)"}
expect:                                      # the run is invalid unless these surprises are produced
  - {producer: world, key: u2.power}
```

## Running

```sh
(cd sitl/semworld-step && go build -o semworld-step .)        # the world fold, pinned to nina-live's version
(cd workspaces/home/domains && METIS_HOME=$PWD/../../../cognition $METISC build .)   # cognition image
(cd devices && $METISC build .)                                # device image
sitl/run.sh workspaces/home/scenarios/cognition/b01-later.yaml # one scenario (metis-agent's python, CUDA libs)
python3 sitl/regress.py                                        # every scenario against sitl/baseline.json
python3 sitl/regress.py --update                               # record a reviewed change as the new baseline
```

A run writes `sitl/runs/<scenario>-s<seed>/events.jsonl` (every world input and reply, every edge, every fired rule,
every adapter call) and `summary.json`. Its findings are surprise records in the workspace (`<workspace>/.metis/surprises`)
with the trace window and the hidden truth per beat (`truth.jsonl`), so `python -m metis.trace kind RECORD` triages them.

**Regressions.** `sitl/baseline.json` holds each scenario's essence (command rules fired, findings, expectations, world
hash). `regress.py` reports NEW findings (surprises to triage), GONE ones (fixed, or a lost producer), CHANGED acts.
A scenario's `expect` states the narrative's norm; a finding against it is a real surprise, kept in the baseline
until a reviewed rule change removes it.

## Status (baseline 2026-11-26)

| scenario | top-down rules | result | triage |
|---|---|---|---|
| `cognition/b01-later` | commitments + attention (Book I) | Nina raises the call again at k=7 after "later", before the person's own return → `no-repeat-before-return` (B01-C01-S03 / C06-S01) | structural: a pack |
| `cognition/b01-completed` | commitments + attention | the person reports it done at k=4; commitments close the ledger but attention still holds the queued reminder and speaks at k=7 → `no-reminder-after-done` (B01-C08-S02) | structural: a pack (a cross-member gap) |
| `devices/b01-c02-ventilation` | devices (merged, alignment only) | the ignoring unit → the world's own surprise `u2.power` | world (probabilistic) |

The generic host (`nina_world/host.py`) serves both compositions unchanged; the person (`person_sim.py`) perceives only
Nina's `say` and answers with reports; the monitors read the truth, no member does. Reruns are byte-identical.
Subsequent research added all four mechanisms below.

## Research suite after the baseline

The suite now includes sixteen home cognition scenarios, the ventilation control and twelve studio scenarios. The aspect matrix and ranking are in cognition/aspects/README.md. The full task and ruling ledger is in sitl/TASKS.md. A matching baseline may contain a narrative violation.

Use `sitl/run.sh --replay sitl/runs/b01-completed-s1/events.jsonl` after running the scenario. Replay rebuilds the outside from the recorded scenario and seed in temporary trace storage and compares every log row, including intermediate world hashes, listener deliveries and final findings. It uses the current compiled image and world map. The transcript header identifies the image. A changed image or divergent row fails replay. Older transcripts need a new run to supply the header.

The require monitor checks a time interval, order checks precedence in observed acts, and never_reads runs a control with one changed private truth field and compares the selected member and channel. An inactive member can pass a negative monitor. Read its trace alongside positive requirements before drawing a conclusion about competence. These are finite experiments.

## Ontology judged by the narrative (the book test set)

The ontology's own checks show that it is consistent, not that it is right. The book test set judges it against the
scenes. Each scenario lives in `workspaces/home/scenarios/book/` (office scenes go in the office's own `scenarios/book/`
once its director includes the ontology) and has:
- `cites`: the scene, e.g. `B05-C03`, `V02-C07`;
- `ontology: true`, so every person's request is asked of her ontology and its answer is logged;
- the person's words as `utterance` events: `text`, plus `expect`, the intent a careful listener would give (`{domain, intent, slots}`, or `{intent: UNKNOWN}` when the words are no request). `context: N` gives the model the N previous utterances;
- a **`decides`** monitor for the scene's norm: `{deed, class, want: [go | held_nothing_against | doubted | turned_away | no_answer]}`. A different answer is a finding, and so is a request that never reaches the ontology;
- `expect`, holding what the scene demands. A finding against it is a surprise to triage, never a reason to edit the scenario.

Exemplars: `b01-c02-ventilation-words` (mild deeds go; the world's own surprise) and `b05-c03-task-with-no-owner`
(a lasting removal waits for confirmation; today a finding, because her own ideas do not reach the feed yet).

## A language model in the loop (`--llm`)

    source ~/.cache/nina-sitl/pinned/env.sh
    sitl/run.sh workspaces/home/scenarios/book/b01-c02-ventilation-words.yaml --llm gpt-oss:20b
    python3 sitl/llm_eval.py --model gpt-oss:20b        # every scenario with utterances: sitl/runs/llm-<model>.json

Without `--llm`, an `utterance` takes its `expect`: that is the oracle, deterministic and certified. With `--llm`, a
local model behind ollama gets the cards' own intent prompt (`orchestrator.intent_turn`, as the voice model gets it)
and maps the words. Its answer goes through the member's card mapper into the house, so a wrong intent has
consequences the monitors see. Each utterance is scored (`same | other | none`; rightly none is `same`) and logged.
`--replay` uses the logged answers and never asks the model again. Model runs are kept apart (`<run>-llm-<model>`) and
are not certification.

First result (`gpt-oss:20b`, think low, temperature 0): the plain request is right. The elliptical "and the living
room's" is mapped to the bedroom again, so the living-room unit is never commanded and the world's expected surprise
does not come.

## The pinned toolchain

`sitl/pinned.sh` builds the CI's toolchain (every Metis repository at its `PIN_*`, `metisc`, metis-agent's Python)
in `~/.cache/nina-sitl/pinned`, cloning local checkouts with `--shared` (they are never touched). Then run
`source ~/.cache/nina-sitl/pinned/env.sh`. Results that differ from CI usually mean a local toolchain.
