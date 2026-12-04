# Round 4 G7 integration

Merged G6 (`360cb95`, including G4 and G5) with `origin/controller/ontology-gate` (`70c7285`). Git merged the branches cleanly. The tests used pinned metisc `e6b1150`, metispy `0570c4b`, and metis-agent `3f6a0e8`.

## Remedy choice

The director collects the ways available for a cause, draws one by `w_remedy(deed,class)`, then passes that deed to agency. The cause includes the quality, level, occurrence and sphere. A carried reading has its own cause. Two causes can select different deeds, even when both concern the same occurrence. If they select the same deed, agency gets one proposal and retains the reasons from both causes. The planner still receives `cause(...)` and keeps its own `option(deed,class)`. Risk warnings and the consent and objection rules retain their G6 behavior.

F10 reproduced on G6 with 13 failures in 126 generated cases. The merged branch passes all 126 original cases and a new control where washing raises humidity and disturbs somebody resting. Each case checks four seeds. Both consequences in the control receive a choice, and one cause can never leave two proposals.

| Trace | Expected change |
| --- | --- |
| Remedy 02, dry air outside | One choice between airing and dehumidifying. |
| Remedy 03, cooking and rain | Cooking, rain and the carried humidity all point to dehumidifying. One idea retains three explanations. |
| Remedy 04 and composed 03, frost | Heating or shutting the opening. The frost explains the one choice. |
| Remedy 05 and composed 13, music next door | Lower the music or shut the opening. The music explains the one choice. |

The trace comparisons check complete states independently at each seed, including both allowed branches where appropriate. The remaining fixtures kept their recorded expectations. The kitchen joint, standalone ontology joint, and legacy watching feed run the Metis sampler with the same port binding as the simulated director. The planner shell and its example load the same plugin as the ontology shells.

## Images and runtime binding

| Composition | Clean image | Price probe |
| --- | --- | --- |
| Devices | `463612c28a25` | Cooling, once |
| Live | `66abfca1c502` | Cooling, once |
| Persona | `6299178a858a` | Cooling, once |
| Persona kitchen | `d37179162bf9` | Cooling, once |
| Office | `12a76bc2b8e4` | Cooling, once |
| Home cognition | `5ac8f31e31e7` | Contains no ontology |

The runtime probe gave the director a high indoor temperature from cooking and cooler air outside. The overlay weighted cooling at 1 and airing at 0. Each of the five directors returned exactly one cooling proposal and left no internal choice tokens. The persona-alone director now has the SITL host. The clean builds use the repository root for Devices, Live, Persona and Persona kitchen, and the cognition root for Home and Office. Certification now covers all six images and the generated remedy cases.

A four-episode forced run of `sitl/notch.py` produced one proposal in every episode. Its synthetic acceptance counts were tied, so the posterior was 0.5 for each deed and it found no probabilistic surprise. The distinguishing weight test is the runtime probe above. These checks cover the pinned Python SITL and local simulation. The separate `nina-live` Go host at `5aa3685` still needs its own `w_remedy` binding to serve these images.

## SITL verdicts

The 13 book scenes receive 14 verdicts per mode. Every `decides` monitor matches in shadow and enforce.

| Book scene | Verdict in both modes |
| --- | --- |
| B01-C02 ventilation words | Begin airing `go` twice |
| B01-C03 tentative preference | Add record `go` |
| B01-C05 research of her own | Begin task `go` |
| B01-C06 simple dinner | Set plan `doubted` |
| B01-C07 quieter night | Lower airing `go` |
| B05-C03 task with no owner | Remove entry `doubted` |
| V02-C03 ask who is coming | Set appointment `doubted` |
| V02-C07 cake on the display | Publish record `doubted` |
| V02-C08 museum visit | Add appointment `go` |
| V02-C08 book exchange | Add entry `go` |
| V02-C09 photo and caption | Remove record `doubted` |
| V02-C11 attribution | Remove entry `doubted` |
| V02-C12 reviewed account | Publish record `go` |

| Persona scene | Verdict in both modes |
| --- | --- |
| B01-C06 cooking timer | Begin timer `go` |
| B03-C01 indirect research control | Begin task `turned_away` |
| B03-C01 recording again | Begin music `go` |
| B03-C02 mechanism search | Begin task `go` |
| B04-C01 music by mood | Begin music `go` |
| B04-C02 temporary demonstration | Tune mood `go` |

All six persona scenarios meet their expectations in both modes. In shadow, the indirect research command runs and the gate records a refusal. Enforce withholds the command. The automatic music act is a retrospective G1 check.

| Kitchen scenario | Verdicts in both modes | Execution |
| --- | --- | --- |
| Evening | Cook `held_nothing_against`, timer `go`, guest stop `doubted` | The stop executes after consent in enforce. |
| Evening without consent | Cook `held_nothing_against`, timer `go`, guest stop `doubted` | The stop runs in shadow and is withheld in enforce. |
| Everybody leaves | Cook `held_nothing_against` | Enforce routes the pause proposal from the director. |
| Wait | Cook `held_nothing_against` | The kitchen reaches `next_wait` in both modes. |

All four kitchen fixtures run in both modes. The two evening fixtures meet all three verdict expectations. The other two fixtures were checked against the kitchen actions in the trace.

## Validation commands

```sh
"$METIS_PY" ontology/check.py
"$METIS_PY" ontology/pysim.py
"$METIS_PY" ontology/pysim.py plan plugins/kitchen/sim
"$METIS_PY" ontology/gen.py remedy
"$METIS_PY" plugins/kitchen/joint.py
sitl/run.sh <scene> --gate <shadow-or-enforce>
"$METIS_PY" -c 'import json; print(*json.load(open("sitl/baseline.json")), sep=chr(10))' |
  xargs "$METIS_PY" sitl/regress.py
```

The ontology check reports `CONSISTENT`. All 96 ontology traces, 15 planner traces and seven kitchen traces pass on seeds 1, 2 and 3. The kitchen joint passes. All 37 recorded SITL baselines match their acts, commands, findings, expectations and world hashes. The 89 catalog and SITL tests pass.
