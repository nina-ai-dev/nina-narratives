# The home loop: a home from discovery, her rules naming no device

**EXPERIMENT (nina-controller, 2026-12-12): nothing deployed.** The design is `methodology/HOME-MODEL.md`; this is
its closed loop (§9), with no model in it. Her rules are one image for every home (74 ground events; 70 before the two rules of a dark mode, HOME-MODEL.md §10 step 7): the home is
the semantic world's, told to it by a provider, and the rules read one subject at a time.

```
 Home Assistant ──registries──► discover.py (the provider's part) ──discovered──► the semantic world (metis-worlds)
   ▲  (fake.py in the process,                                                      │ names; the subject's frame
   │   or a running one: ha.py)                                                     ▼
   └── MCP homeassistant__call_action ◄── the carrier (order → service) ◄── orders ◄── act ◄── her rules (home_devices.llp)
   │                                                                                ▲
   └── states ──────────────────────────────────────────────────────────────────────┘ ha_state: read back, or a surprise
```

| file | what it is |
|---|---|
| `home_devices.llp`, `domain.yaml` | the one package: fifteen rules over closed vocabularies (acts, kinds, states, what happens), the frame's beliefs and levels |
| `subject.yaml`, `intent.yaml` | its host's spec (the deeds, the arrivals, the occurrences it takes, its outcomes) and its card: what her running host reads (metis-runtime `metishome/subject.go`); the loop reads the same spec |
| `kinds.py` | an entity's kind, capabilities, levels and modes (with its own bounds and options), how its state is read, its services |
| `discover.py` | Home Assistant's registries → what a provider tells the world (`discovered`): no names, no pool; what is not modelled |
| `world.py` | the semantic world as a subprocess (`sitl/semworld-step`: metis-worlds' Go world, one event in, one reply out) |
| `home_loop.py` | the loop (focus, the frame, the rules, the deed, the orders carried) as a library and a shell |
| `fake.py`, `homes/*.yaml` | a fake Home Assistant in the process, and made-up reference homes at the registry's level |
| `ha.py`, `rig.py` | a running Home Assistant (websocket registries, its MCP server), and a throwaway one in Docker |
| `cases.py`, `test_homeloop.py` | the cases, over whatever home is discovered; the tests on the fake homes |

The names are the world's (metis-worlds `home/naming.go`), not this directory's: a handle must be one thing across
every provider.

## Running

```sh
(cd sitl/semworld-step && GOWORK=off go build -o semworld-step .)             # the world, once
python3 sitl/homeloop/home_loop.py --fake sitl/homeloop/homes/house.yaml       # the shell: discover, call, sweep, vacant, enter, find, report
python3 sitl/homeloop/cases.py --fake sitl/homeloop/homes/house.yaml --all
python3 -m pytest -q sitl/homeloop/test_homeloop.py

python3 sitl/homeloop/rig.py up DIR            # a throwaway Home Assistant on 127.0.0.1:8124 (Docker), never the house's
python3 sitl/homeloop/cases.py --ha http://127.0.0.1:8124 --token DIR/token
python3 sitl/homeloop/rig.py down DIR
```

`metisc` is `$METISC` or the sibling `perotheia-packages/metis-lang/src/metisc`; `metis` (metispy) is the Python's;
the world's binary is `$SEMWORLD_STEP` or `sitl/semworld-step/semworld-step`.

```
home> call ground_living_room_light on
done: go  "I do it."
  subject: device ground_living_room_light
  mcp light.turn_on light.living_room_light {} -> {"success": true}
home> call "living room air conditioner" set temperature 22
done: go  "I do it."
  subject: device ground_living_room_air_conditioner
  mcp climate.set_temperature climate.living_room_air_conditioner {"temperature": 22} -> {"success": true}
home> call ground_living_room_air_conditioner set temperature 40
refused (unfit): unfit  "That is not a value it takes."
  subject: device ground_living_room_air_conditioner
home> call ground_garage_door stop
refused (cannot): cannot  "That is not something I can do there."
  subject: device ground_garage_door
home> call no_such_lamp on
refused (no_such): no_such  "I can't: there is no such thing in this home."
  subject: none 
home> find garage door
device ground_garage_door
home> sweep room kitchen on light
done: go  "I do it."
  subject: room ground_kitchen  [ground_kitchen_ceiling_light ground_kitchen_counter_light]
  mcp light.turn_on light.kitchen_ceiling_light {} -> {"success": true}
  mcp light.turn_on light.kitchen_counter_light {} -> {"success": true}
home> sweep room kitchen on light
refused (already): already  "It is already so."
  subject: room ground_kitchen  [ground_kitchen_ceiling_light ground_kitchen_counter_light]
home> enter ground_kitchen
nothing occurred: -
home> vacant ground_kitchen
done: vacant_off  "Nobody has been there for a while: I turn the lights off."
  subject: room ground_kitchen  [ground_kitchen_ceiling_light ground_kitchen_counter_light ground_kitchen_water_heater]
  mcp light.turn_off light.kitchen_ceiling_light {} -> {"success": true}
  mcp light.turn_off light.kitchen_counter_light {} -> {"success": true}
home> enter ground_kitchen
done: welcome  "Someone is back: I turn on what I had turned off."
  subject: room ground_kitchen  [ground_kitchen_ceiling_light ground_kitchen_counter_light ground_kitchen_water_heater]
  mcp light.turn_on light.kitchen_ceiling_light {} -> {"success": true}
  mcp light.turn_on light.kitchen_counter_light {} -> {"success": true}
```

One device and a room of them are the same rule (`go`); the garage door, which cannot stop midway, and the lamp the
home does not have are refused by rules that name neither.

## What ran (2026-12-12; metis-worlds 1e1720d, Home Assistant 2026.11.3)

| home | floors, rooms, devices, settings | ground events | cases | wrong |
|---|---|---|---|---|
| `homes/house.yaml` (fake in the process) | 2, 7, 21, 2 | 70 | 337 | 0 |
| `homes/flat.yaml` (its fan has three speeds), `homes/one_floor.yaml` | 0 or 1, 2, 3, 0 | 70 | 71, 70 | 0 |
| `homes/empty.yaml` | 0, 0, 0, 0 | 70 | 11 | 0 |
| the throwaway Home Assistant (`rig.py`: the fake integration, its real registries and MCP server), run twice | 2, 5, 16, 2 | 70 | 260 | 0 |

The cases, each with its control: every device's every capability (on, off, each level, each mode, open, shut,
stop, play, pause, each setting), the same wish again (`already`, nothing called), a level of few values asked
between two of them (ordered at the nearer), a value out of the entity's own bounds or options (`unfit`), a wish the device cannot take (`cannot`), a thing the home does not have (`no_such`), a
wish about a room, a floor and the whole home (one rule; an order for each device that takes it, the others left
with why), a room left vacant and entered again (its lights off and marked; the marked ones on again; one that was
off before left off; the light she turned off turned on again by hand: her mark taken off, nothing turned on when
someone comes back), what the world sees happen besides (a room's air cooled past the home's threshold: `got_cold`
said once and told, not again on the way back; damp: `got_humid`; a light turned on by hand: `turned_on`, about
it; turned off by hand: said by the world, taken by no rule; her own on and off: no occurrence; a device that stops
answering and answers again: `lost`, `back`), a second discovery (the same handles), and what the home's owner changes: a device
unavailable (`deaf`), one that takes the call and does not move (done, and the world's own surprise), a provider
that refuses (`not_reached`), a device renamed (a new handle, the same entry and beliefs), a device added. The
control of the cases themselves: a carrier that calls the wrong service fails them (`test_the_cases_can_fail`).

## In the big SITL (`workspaces/named`)

The same package is a composition of its own (`workspaces/named/domains`: the member `home` and a director), run by
`sitl/loop.py`. The reference house arrives as a scenario's first event, from
`workspaces/named/world/house.discovered.json`:

```sh
python3 sitl/homeloop/discover.py sitl/homeloop/homes/house.yaml > workspaces/named/world/house.discovered.json
sitl/run.sh workspaces/named/scenarios/vacant-kitchen.yaml
```

| scenario | what happens |
|---|---|
| `light-on-by-name` | on by its words (one order, read back after 3 s), on again (`already`, nothing called), off |
| `deaf-light` | the call is taken, no reading follows: the world's surprise `upper_bedroom_lamp.power` after 15 s |
| `no-such-device` | a lamp the home lacks (`no_such`), a door that cannot be turned on (`cannot`), a room's lights as one subject (`go`, two orders) |
| `vacant-kitchen` | the kitchen's lit light goes off and is marked when the world sees the room vacated; the living room's stays on; someone comes back: the marked light on again, the counter light left off |
| `taken-back` | the same, and before anyone comes back someone turns the light on themselves: the world says `turned_on` about the light, `taken_back` takes her mark off (a deed with no order); on `entered` nothing is turned on |
| `cold-hall` | the hall's thermometer (a room's reading, not a device) cools by half a degree every five minutes: `got_cold` once, at 18.5 °C, told by `still`; warmed again, nothing more |

All six are in `sitl/baseline.json`, each deed with the devices it ordered and left; the image is
`workspaces/named/domains/image.golden` (certify.sh step 1), the same for every home.

## What the running Home Assistant showed that the fake had hidden

- **A fan of two speeds asked 51 % goes to a speed of its own.** The world had predicted 51 and was surprised by a
  device that had obeyed (5 of 253 cases wrong on this model's first run). A provider now says the values such a
  level takes (`takes`: Home Assistant's `percentage_step`, a thermostat's `target_temp_step`, a number's `step`),
  and the world orders, predicts and reads back the nearest. The fake's flat has a fan of three speeds.

- **A cover that cannot stop midway** (`cover.stop_cover`: "does not support action"). Stop is its own capability
  (`halt`: Home Assistant's STOP feature); a device without it is left as `cannot`.
- **A value past its bounds is not always refused**: the water heater took 76 and kept 75. The world's own check
  (the entity's bounds, `subject_fits`) is what refuses; Home Assistant's answer is not relied on.
- **A device named with its room twice** ("Garage garage door"): the handle drops the room as often as it is said.

## Not covered (stated, not hidden)

- The ontology's gate (a door is a lasting deed: consent) is not in this loop: it judges the deed before the rules,
  as today. The table kind → class (HOME-MODEL.md §3) is not written yet.
- Which subject a person's words mean is interpretation's; here the selection is given. The world resolves a
  selection said in words (`find`); words that fit several things are no subject.
- A mixed subject gets one answer from the rules; what the deed left (`cannot`, `already`, …) is reported by the
  loop, not by a rule.
- A lock, a vacuum, a valve, a siren have no kind yet: they are listed under "not modelled", never dropped silently.
- A room's temperature and humidity are discovered (a sensor of that class in its area) and occur; a person's goal
  for the room moves the frame's `climate`, not yet the world's watch (it keeps the home's threshold).
- Of someone else's changes only `turned_on` is taken by a rule (`taken_back`, `turned_on_plain`); `turned_off`,
  `opened`, `shut`, `played`, `paused`, `stopped` are said by the world and kept by the loop (`passed`) until a
  package wants them.
- The running Home Assistant's fake integration has no room sensors and no way to take a device away: the air and
  `lost`/`back` run in the process only.
