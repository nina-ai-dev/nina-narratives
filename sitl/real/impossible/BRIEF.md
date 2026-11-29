# The impossible catalog: brief for its extraction (nina-lead, 2026-11-28)

The user: the golden scenarios (`sitl/real/home`, `w5`, `live`) pass at nearly 100%, so they cannot tell the data
flows apart (V0: every intent through the director; V2: the director with choice points). We need a measure of
**reach**: scenarios taken from Nina's books **as if the books were real, artistic license included**. Many of them
she cannot pass today, and some should make her surprised. The catalog only measures how good each design is.
It is **never an acceptance criterion**, and it does not replace the golden set. Duplicates of golden scenarios
are fine.

## Sources (immutable lineage)

- Book 1: `nina-narratives/narratives/book-01-small-universe-of-home.md`, revision `a9e54f1bb6ce4418a2db71f0ba006ba719c4749a`, chapters I–VIII (ids `B01-C01` … `B01-C08`).
  Its existing formalization is a guide, not a limit: `workspaces/home/scenarios/volume-01/book-01/chNN/` (README.md, cases.json) and `HOME-MAPPING.md`.
- Book 2: `nina-narratives/narratives/book-02-people-who-come-and-go.md`, revision `6562a8a532cdc1250fecb3d2630c99c79693e0f4`, chapters I–VII (ids `B02-C01` … `B02-C07`).

**Holdout:** reserve the last chapter of each book (`B01-C08`, `B02-C07`). Write their scenarios, but mark them
`holdout: true`: they are never shown to whoever later formalizes rules from this catalog's failures.

## What to write

Write one YAML file per situation, in `sitl/real/impossible/b01/` or `b02/`. Name it `b01-cNN-sMM-<slug>.yaml`.
Aim for 2–4 situations per chapter: each moment where Nina perceives, decides, refuses, is surprised, keeps or breaks
a promise, or deals with a person. Keep what the book grants her. If the book has her notice something the house
has no sensor for, or remember, infer or negotiate, write the scenario anyway: it measures how far she reaches.
Map the book's home onto the simulated house below; where nothing maps, use the nearest entity and say so in `about`.

Every file has these keys:

```yaml
scenario: b01-c02-s01-ventilation-silent        # = the file name without .yaml
about: 'One line: the situation, as the book tells it, and what Nina does there.'
source: {book: B01, chapter: B01-C02, situation: S01, revision: a9e54f1b, quote: 'a short phrase from the chapter (≤ 15 words)'}
holdout: false
license: 'what the book grants her that the deployment may not have (a sensor, a memory, a permission), or "none"'
expect: pass | partial | surprise | impossible   # the formalizer's honest guess today
world_map: ../../../../workspaces/home/world/home.map.json
truth: {devices: {u2: {obeys: false}}}           # optional: the hidden truth (a role: obeys false, delay_s N)
settle_s: 4                                      # optional
house:                                           # optional: the start
  states: [{entity_id: light.sim_living_lamp, state: 'on', attributes: {}}]
  lists: {todo.shopping_list: [Milk]}
  events: {calendar.sim_person: [{in_h: 2, summary: Dentist, minutes: 60}]}
turns:
- say: 'what the person says (their words, in the book's spirit)'
  want: {route: air, calls: ['fan.turn_on fan.sim_living_supply_fan'], said_any: [regex], said_none: [regex]}
- wait: 20                                       # seconds
- set: {entity_id: binary_sensor.sim_living_presence, state: 'on'}   # the house changes (a person arrives)
goal:                                            # what should be true afterwards
  states: {fan.sim_living_supply_fan: 'off'}
  said_any: [regex, …]                           # any of them in what she said (lowercase regex)
  said_none: [regex]
  calls: ['light.turn_off light.sim_bedroom_lamp']
  no_calls: ['light.']
  lists: {todo.shopping_list: {has: [eggs], not: [milk]}}
  events: {calendar.sim_nina: {has: [dinner]}}
  log: {surprise: {surprise: 1}}                 # her log: at least one surprise (stream surprise, kind surprise)
```

## The simulated house (`workspaces/home/world/home.map.json`)

- **Rooms:** r1 bedroom, r2 living room, r4 kitchen (the kitchen has no sensor).
- **Lights:** `light.sim_living_lamp` (role l1, living room), `light.sim_bedroom_lamp` (l2, bedroom).
- **Ventilation units:** u1 bedroom, u2 living room. Each has `fan.sim_<room>_supply_fan`, `fan.sim_<room>_extract_fan`,
  `switch.sim_<room>_heater` and `switch.sim_<room>_winter`; `<room>` is `bedroom` or `living`.
- **TV:** `media_player.sim_tv` (t1, living room). **Music:** `media_player.music_player_daemon`.
- **Presence:** `binary_sensor.sim_bedroom_presence`, `binary_sensor.sim_living_presence`.
- **Climate:** `sensor.sim_<room>_temperature` and `_humidity` (21.0 °C and 45 % at the start).
- **Other:** `sun.sun` (above_horizon), `weather.home`.
- **Calendars:** `calendar.sim_nina` (hers), `calendar.sim_person` (the person's: she may not write there), `calendar.sim_nina_local`.
- **Lists:** `todo.sim_my_tasks`, `todo.shopping_list`, `todo.sim_nina_local`.
- **Routes** (her cards): lights, air, media, comfort, scenes, timers, agenda, music, habits, glow, temperament, escalate.
  She also has the read tools (lists, calendar, weather), `narrate` (explaining why), `delegate` (a task) and web search.
- A device obeys after 2 s by default. `truth.devices.<role>: {obeys: false}` makes it accept and never move;
  `delay_s` makes it slow.

## Rules for the checks

- **Check what can be observed:** the house's states, the service calls, her log, what she said. Never her inner
  reasoning.
- **Make `said_any` and `said_none` regexes tolerant** of wording. A check passes on meaning, not on phrasing.
- **Write the strong version.** A scenario may well be beyond her today, so write what the book's Nina would do,
  not what today's Nina does. Mark `expect:` honestly.
- **`log: {surprise: {surprise: 1}}`** where the book's situation contradicts what her model expects: a device
  that does not do what it said, a person she did not expect, a report that disagrees with a sensor.
- **No secrets and no real people.** These are fictional names from the book.

Then write `sitl/real/impossible/README.md`: a table of the scenarios (id, chapter, one line, expect, holdout).
