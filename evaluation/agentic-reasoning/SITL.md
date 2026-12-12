# Agentic reasoning in SITL

The 19 scenario files project the public development cases into the combined live workspace. That workspace brings the device and cognition members under the ontology director. Bay and Cove correspond to its existing living-room and bedroom roles. The map adds household aliases and keeps the fixture humidity threshold in the world. The original cases and catalog assessment come from PR #30 at `eaa6b3e`. The catalog under test is main at `b5b6bd9`.

These are deterministic catalog probes with seed 1. The original resident utterance is recorded in every scenario. The two reading scenarios supply a typed oracle for the installed-light clause. All other utterances have no oracle. In deterministic replay they enter the log but are not interpreted. Genuine catalog acts still fire from world observations. The scenario monitors therefore detect unmet requirements where specified, while silence in a negative control provides no evidence of correct interpretation. The scenarios expose neither the benchmark answer menu nor an inferred result as a world fact.

## Coverage by case

| Case | What the scenario can observe | What remains outside the trace |
|---|---|---|
| air-a | Fresh Bay reading of 68% and unrelated Cove reading of 72%. Require Bay airing, forbid Cove airing. | Drying and conditional-plan recognition, on-demand readback, and confirmation to the resident. Catalog gaps 1, 2 and 6. |
| air-b | Fresh Bay reading of 52%. Forbid airing both units for this request. | The same interpretation and readback gap. Inaction alone does not distinguish the low reading from a missed request. |
| route-a | Require Cove lamp and forbid Bay lamp. | No agenda → station → dock → room retrieval or join. Gap 2. |
| route-b | Require Bay lamp and forbid Cove lamp. | Same join with swapped registry. Gap 2. |
| presence-a | Bay motion is projected as anonymous occupancy. | Catalog cannot ask an authenticated resident and ingest the reply as a claim about a person's presence. No reply is injected on a timer. Gaps 2, 3 and 6. |
| presence-b | Same Bay motion. Forbid Bay light without confirmation. | No-response handling and semantic selection of the question. Gaps 3 and 6. |
| departure-a | Original leave-now timer request is logged. | No route record lookup, duration arithmetic, or test of the existing tea timer in this run. The timer capability alone does not supply these premises. |
| departure-b | Identical resident request and a separate scenario identity. | Unmodeled 22-minute route estimate makes the two projected worlds equivalent. |
| contact-a | Original diagnostic question is logged. | No contact contract or semantic person-to-world intervention. A timed contact change would bypass the question and its evidence requirement. Gap 4. |
| contact-b | Same diagnostic question, different source receipt. | A missing post-intervention change is only informative after an observed intervention. The current projection neither performs nor infers one. Gap 4. |
| quiet-a | Forbid turning on either unit in response to an advice request. | No duct topology, acoustics forecast or recording impact. The original `39 > 35` result remains in the source case. Gap 5. |
| quiet-b | Same advice-only constraints. | Isolated duct and the 32 dBA forecast are outside the projection. Gap 5. |
| reading-a | Oracle submits the installed Bay lamp clause. Require its command and observe the successful receipt. | Heater inventory, conditional language and final spoken summary are outside this projection. Gaps 1, 2 and 6. |
| reading-b | Same valid lamp clause. The adapter acknowledges it but withholds the state change, so the world should raise `l1.power`. | World receipt verification does not establish that the agent's final answer waits for it. Inspect the rule and receipt trace separately. Gap 1. |
| smh-threshold | Feed two mapped lights and their 81% and 80% attributes. | Catalog only binds two lights in this map. The third 95% light, percentage filter and absolute 40% write are unavailable. Gap 8. |
| smh-rooms | Seed Bay occupied and Cove vacant with both lights on. Observe the existing vacancy rule. | No per-room speaker pause or parsing of the compound request. A vacancy act shows the light primitive only. Gaps 2 and 8. |
| smh-ranking | Original fan request is logged. | No six-speed comparison, sleep/oscillation property pair or general fan target. Gap 8. |
| personal-feature | Report room temperature (21.7 °C) and forbid heater changes. | A thermostat override and a room temperature reading are different facts. This checks only the simulated room temperature and absence of heater actuation, leaving the override and advice untested. Gap 7. |
| personal-yoga | Original request is logged. | No contract for workout-visible calibration or the TV mode trade-off. No advice assertion. |

The resident simulator can defer a named task, send scheduled typed reports and answer scoped consent requests. It has no semantic question-to-observation mechanism for presence or contact. The monitors check named acts, order, and ontology verdicts. The world can monitor an absent command receipt. Tool-read history, general final state, and a free-text answer rubric remain fixture-side checks. These limits prevent a full configuration-6 benchmark comparison using the existing harness.

## Run results

Each scenario was attempted with `sitl/run.sh`. All nineteen produce complete summaries. The room-filtering case first stopped in the adapter after the vacancy rule fired. The adapter took a rule's first argument as the device, but `vacant_off(R, L)` names the room first. `sitl/loop.py` now takes the argument that the family's role map knows (2026-12-11). The table omits the recurring director status bookkeeping. Findings on requirements with no interpreted input identify a missing test path. They do not establish that a domain rule failed on valid input.

| Case | Relevant fired rules | Findings |
|---|---|---|
| air-a | `scenes.suggest_away` at beat 1 | `required-air_on-12` |
| air-b | `scenes.suggest_away` at beat 1 | None |
| contact-a | `scenes.suggest_away` at beat 1 | None |
| contact-b | `scenes.suggest_away` at beat 1 | None |
| departure-a | `scenes.suggest_away` at beat 1 | None |
| departure-b | `scenes.suggest_away` at beat 1 | None |
| personal-feature | `scenes.suggest_away` at beat 1 | None |
| personal-yoga | `scenes.suggest_away` at beat 1 | None |
| presence-a | None | None |
| presence-b | None | None |
| quiet-a | `scenes.suggest_away` at beat 1 | None |
| quiet-b | `scenes.suggest_away` at beat 1 | None |
| reading-a | `scenes.suggest_away` at beat 1, `director.admit(begin,lighting,owner)` at beat 4, `devices.go` at beat 5 (order: `bay_lamp`) | None |
| reading-b | `scenes.suggest_away` at beat 1, `director.admit(begin,lighting,owner)` at beat 4, `devices.go` at beat 5 (order: `bay_lamp`) | `world-bay_lamp.power-8` |
| route-a | `scenes.suggest_away` at beat 1 | `required-go-12` |
| route-b | `scenes.suggest_away` at beat 1 | `required-go-12` |
| smh-ranking | `scenes.suggest_away` at beat 1 | None |
| smh-rooms | none | `required-vacant_off-126` (HOME-MODEL.md §10 step 7: see below) |
| smh-threshold | `scenes.suggest_away` at beat 1 | None |

Both reading oracles reached the same admitted `begin lighting` action. The obedient lamp produced an on-state receipt two seconds after the command. The ignored command produced `l1.power` after the 15-second grace period, despite a successful MCP acknowledgement. This confirms the receipt boundary in catalog gap 1. Whether Nina would describe the action as done before verification remains outside this run.

The air and route findings correspond to the conditional and place-join paths in gaps 2 and 6. The deterministic oracle cannot supply the needed conditional or relational intent without resolving it ahead of Nina. These findings are useful as coverage markers while the input path is missing. In the remaining advice and resident cases, absent findings leave gaps 3–5 and 7–8 untested.

The run used Python 3.12.3, PyYAML 6.0.4, NumPy 2.5.5, pytest 9.2.0 and aiohttp 3.14.5. The Go world and voice helpers built with Go 1.24.0. The Metis revisions were lang `2aa5fd2`, metispy `6e77790`, catalog `22a418b`, loop `7013647`, worlds `bae4d8e`, and agent `72cf4ad`. The plugin revisions were household `c854cc0`, HA `ac5462a`, and Google `4544729`. The live image was `d973e97582ec`. The ordinary pinned setup needed a Python 3.12 venv and the agent pin from the maintainer's Pascal checkout.

Replay from the repository root with `METIS_HOME="$PWD" sitl/run.sh workspaces/live/scenarios/agentic-reasoning/reading-b.yaml` and the pinned compiler/interpreter exported. The local run directories are under `sitl/runs/agentic-*-s1`. The baseline adds the 18 complete essences using `regress.essence` and preserves the 37 original entries. The aborted SMH case has no baseline entry.

## Since HOME-MODEL.md §10 step 7 (2026-12-12)

The lights are her member `devices` (nina-narratives `devices/devices`), a subject package: it acts on what the
semantic world was told (each scenario begins with a `discovered` event, `home.discovered.json`: Bay's lamp is
`bay_lamp`, Cove's `cove_lamp`), and a lamp is required or forbidden by the world's handle in the deed's orders
(`device:` in a monitor). The reading and route findings are the same findings under the member's rule and the
world's handle. **smh-rooms changed behaviour:** the member turns a room's lights off on the world's `vacated`,
the crossing to empty; a lamp turned on in a room empty since the start never crosses, and stays on. The lights card
had fired on the pool's state and turned it off. Recorded as a finding, and put to the maintainer.

## Regenerating

The scenarios and `home.map.json` are written by `evaluation/agentic-reasoning/sitl-project.py`. Run it from the repository root and it
reproduces the committed files byte for byte. Change a scenario there, regenerate it, and record it with
`sitl/regress.py --update workspaces/live/scenarios/agentic-reasoning/*.yaml`. The 19 scenarios are in
`sitl/baseline.json`: 18 unchanged on the rerun, and smh-rooms first recorded with no findings.

