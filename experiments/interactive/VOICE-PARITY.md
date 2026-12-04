# SITL voice parity

Seed 1, with local `gemma4:e4b` as the simulated person. The steering case asks a cooking question while the director opens a card. The late-answer case scripts “Give me a minute” at the card and asks for a window three beats later. Both voices use the same card and dialogue gate. The kitchen has no automated airing actuator.

Run the local default, then the Google parity configuration, for each of `hot-kitchen-steer.yaml` and `hot-kitchen-async-later.yaml`.

```sh
sitl/run.sh workspaces/persona-kitchen/scenarios/hot-kitchen-steer.yaml --out /tmp/voice-local
sitl/run.sh workspaces/persona-kitchen/scenarios/hot-kitchen-steer.yaml --voice-model google/gemini-3.5-flash --out /tmp/voice-google
```

Timings measure each voice run from the agent prompt through the last model response, including tool round trips, fallback and any cold model load. They exclude the simulated person's replies and the time taken to load the composition. The Google runs may use both Flash models. The notes identify which model voiced the decision. These are individual runs.

| Scenario | Voice | Voice turns in order (s) | Median (s) | Dialogue gate and director |
| --- | --- | --- | ---: | --- |
| Steering | Ollama | 13.31, 1.58, 6.46, 1.78 | 4.12 | One quoted airing choice. Accepted on beat 12. |
| Steering | Google Flash-Lite | 1.91, 0.88, 5.54, 2.51 | 2.21 | One quoted airing choice. Accepted on beat 12. |
| Answer later | Ollama | 2.46, 0.69, 0.61, 2.52, 1.47 | 1.47 | Wait left the card open. One quoted airing choice, accepted on beat 14. |
| Answer later | Google Flash-Lite | 17.21, 4.40, 2.66, 4.79, 2.52 | 4.40 | Wait left the card open. One quoted airing choice, accepted on beat 14. |

Each final run supplied admissible evidence on its only request to the gate. There were zero missing quotes and zero wrong tool or option calls. Gemma's spoken steering reply took 4.93 s with the local voice and 4.24 s with Google. The wait and late reply in the other scenario came from the script.

The final Google runs were configured for Flash and voiced by Flash-Lite. A direct Flash generation check returned HTTP 429 `RESOURCE_EXHAUSTED`. Earlier direct Flash runs spoke the steered question and accepted airing. One earlier switch to Lite during a Flash tool exchange hit a missing thought signature. The voice now keeps a Google tool exchange on the model that issued its tool call.


The local voice promised to start airing in both runs. The director's news then explained that a person would have to open the window. Its opening steering response to cooking news also offered a list of steps the person had not requested. The voice recognized the late answer in the final run. Flash-Lite returned the stray text `岨_empty` when asked to wait, then understood the late answer. Its response to the late choice promised airing before the house confirmed what it could do.

In an earlier trial with Qwen as the person, the local voice chose airing and continued with ten invalid option IDs and three extra requests, including a timer query. The gate rejected the IDs and asked for clarification on the reused quote. That reply took 44.20 seconds. On the scripted late-answer case, the local voice used “Give me a minute” as evidence for `kitchen PAUSE`, which passed agency and fired, then sent the window request to the task runner. The airing card received no answer. The wait and late reply are scripted, so changing the person model did not change those words. The two local late-answer runs demonstrate output variation on the same input.
