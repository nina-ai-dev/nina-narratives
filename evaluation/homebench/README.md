# HomeBench through a running Nina

The maintainer (2026-12-11): run HomeBench's test split through Nina in one session, all of it on the local model,
her plugins loaded and Home Assistant holding a fake device for everything the benchmark names. Keep her event log,
traces and surprises as a corpus, and mine it afterwards. HomeBench's cases are written by people to test home
assistants on multi-step requests and on what the home actually has, so they are no less real than the kind of
request Nina is asked.

**Status: a harness, unvalidated as a measurement.** Its verdicts compare the household's final state with what
the answer key's calls would leave. That reads a refusal of an `error_input` clause as correct only through the
state it leaves, never through what she said.

## Parts

| part | where | what |
|---|---|---|
| the households | `ha/custom_components/homebench` | a Home Assistant integration in Home Assistant's own model (one config entry; each appliance a device in the device registry, with its maker's model and its room's area; its entities, where its state lives, in the device's area, named after it): a household's rooms as areas, its devices as native entities (light, climate, water_heater, fan, humidifier, cover, media_player, switch + number for aromatherapy, sensor + button for the trash), exposed to Assist and so to HA's MCP server. `homebench.load {home_id}` (a new household: made anew; the same one: reset), `homebench.state` (the household in HomeBench's terms), `homebench.clear`. A household may name its floors (`floors: {Ground: [rooms]}` beside `home_status`; HomeBench's own have none): each a floor in the floor registry. No real device is touched. |
| her | nina-live `scripts/harness/office.sh` | `PREMISES=house HOME_PROVIDER=ha TASKS=local TYPED=1`: her persona, her home through the Home Assistant plugin's module, her tasks on Ollama (`gpt-oss:20b`), her panel's `task` action (a goal to her task runner as a person's request, past her voice) |
| the driver | `run.py` | sorts the cases by household. Per household: load it and restart her (her map is discovered anew). Per case: reset, type the request, await her task's end, read the state back. Writes one row per case, then copies her log. |
| the miner | `mine.py` | reads a corpus (its rows and her `nina.db`) and says why each case ended as it did: verdicts by family; per attribute asked, right, wrong or untouched, and whether she ever got it right (never: a gap in her domains, not in her reasoning); one primary cause per case; her tools and rules by status; her task loop by verdict; answers that say something was done when nothing was (a sentence match, checked by hand on one run). `--vs` sets a second run over the same cases beside it, `--json` writes the tables. Aggregates only; `--show N` prints cases for reading on this machine. |

The data is HomeBench's test split as the agentic-reasoning suite extracts it
(`evaluation/agentic-reasoning/established/extract.py` → `established/local/`). It stays on the machine. So do the
households file in Home Assistant's config (`<config>/homebench/homes.jsonl`) and every corpus `run.py` writes. Only
the code is committed.

## Run

```sh
# Home Assistant: the integration and the households (then `homebench:` in configuration.yaml, and a restart)
cp -r evaluation/homebench/ha/custom_components/homebench <ha-config>/custom_components/
mkdir -p <ha-config>/homebench && cp <local>/homes.jsonl <ha-config>/homebench/

# her, once (nina-live beside nina-narratives; METIS_LANG_DIR at nina-live's pin)
DIR=~/nina-harness/homebench PREMISES=house HOME_PROVIDER=ha TASKS=local TYPED=1 PANEL_PORT=18881 MPD_PORT=6621 \
  METIS_LANG_DIR=… nina-live/scripts/harness/office.sh prepare

# the cases (the starter set: established/starter-ids.jsonl; none given: every request)
NINA_HARNESS=nina-live/scripts/harness/office.sh DIR=~/nina-harness/homebench PANEL_PORT=18881 MPD_PORT=6621 \
  python3 evaluation/homebench/run.py <local> <out> --ids <local>/../starter-ids.jsonl
```

`<out>/cases.jsonl` holds one row per case:

- the request and its key;
- her task: id, end, result, turns, calls, and the tools with their args and results;
- `asked`: what the key's calls change; `did`: what changed; `missing`, `extra`;
- `key_unapplied`: calls the key makes on what the household does not have;
- `verdict`: `exact`, `wrong`, or `beyond`;
- `seq`: the range of her events, in the `nina.db` copied beside it.
- `loop`: her task's loop, one entry a request (nina-live `tasks.trace`, on in the harness unless `TRACE=0`): its
  time, stop reason, calls, tokens in, out and reasoning, the characters of her thinking and of her words, and the
  request's size (messages, tool results, characters, and how much of it the runner put before the transcript). The
  whole `turn` event, with her thinking and what was put before, is in `nina.db` (stream `task`, kind `turn`);
- `metis`: what her rules and her world did within the case: events by `stream:kind` (gate claims, ontology
  crossings, the director's questions, ticks, the rules' results), and the rules' results by status.

## What the harness is not

- **Her voice is not in it.** The typed task goes past Gemini Live. Her voice still connects at her start and stays
  idle.
- **Memory carries over.** One household's cases run in one session of hers: her memory and her world carry from one
  case to the next, as a house's would.
- **Her tasks control devices only through her own cards.** The Home Assistant plugin gives her tasks `ha_find`,
  `ha_automation` and `ha_diagnose`, not HA's device intents. A device kind without her card (climate, cover, fan,
  brightness, volume) is refused or fails by design: that is the gap the corpus measures, not a harness fault.
- **Rooms past her slots are not mapped.** Her map has 8 room slots. A HomeBench household has 12–13 rooms, so
  discovery leaves the rest out (`home.discovery.json`).

## First run: the 72 starter cases (2026-12-11)

These are aggregate counts. The rows stay on the machine. Revisions: nina-live df7ac4b, nina-ha-plugin ac5462a,
nina-narratives f0e8e6c, gpt-oss:20b on Ollama, Home Assistant 2026.11.3.

- **Every task ended.** 72 of 72 ended `done`; the median task took 5.5 s, the longest 35.5 s. The whole run took
  16 minutes, 51 households.
- **Verdicts:** 23 `exact`, 47 `wrong`, 2 `beyond`. The 23 exact are all cases whose key is `error_input` only:
  nothing was to change and nothing did.
- **No case with a change asked was done in full.** Two were partial: a light on or off, done through her lights card.
- **She mostly declined without trying.** 56 tasks called no tool. The calls that were made: home_comfort 10,
  home_air 6, home_lights 3, ha_find 3, home_routines 1.
- **Six times she said she had done something and nothing changed.** In five of the six she called no tool at all.
  This is the defect to fix first: a task's last words are not checked against its calls.
- **Her reasoning leaked into her answer once** ("We need to respond to user's request: …").
- **The data has a typo.** HomeBench's keys say `ding_room` where the request says "dining room" (9 cases). Her
  "there is no … in the dining room" is then the data's fault, not hers.

## Mine

```sh
python3 evaluation/homebench/mine.py <corpus>                 # the report: aggregates only
python3 evaluation/homebench/mine.py <corpus> --vs <corpus2>  # two runs of the same cases (an A/B)
python3 evaluation/homebench/mine.py <corpus> --show 5        # with cases to read (local only: never commit or paste)
```
