# The home loop: Home Assistant's devices in her rules, by name

**EXPERIMENT (nina-controller, 2026-12-12): in no composition, nothing deployed.** The design is
`methodology/HOME-MODEL.md`; this is its closed loop (§9), with no model in it:

```
 Home Assistant ──registries──► discover.py ──► the home by name ──► instance.py ──► metisc ──► her rules (home_devices.llp)
   ▲  (fake.py in the process,      (naming.py, kinds.py)    home.llp + home.map.json                    │
   │   or a running one: ha.py)                                                                           ▼
   └── MCP homeassistant__call_action ◄── the carrier (name → entity, the command → the service) ◄── a fired command
   │
   └── states ──► readings by name (ok | missing, is_on | is_off, open | shut, playing | paused | idle) ──► the next beat
```

| file | what it is |
|---|---|
| `home_devices.llp`, `domain.yaml` | the lifted domain (spec 12): abstract `floor room device setting`, one rule family per capability |
| `naming.py` | a room's and a device's name from Home Assistant's own words; unique, an identifier, never a word of the rules |
| `kinds.py` | an entity's kind, capabilities, levels and modes (with its own bounds and options), readings, services |
| `discover.py` | the registries → the home by name, what is not modelled, the naming findings and checks, what a rediscovery changed |
| `instance.py` | the home → `home.llp` (names as type members, topology as static facts), built with `metisc` |
| `fake.py`, `homes/*.yaml` | a fake Home Assistant in the process, and made-up reference homes at the registry's level |
| `ha.py`, `rig.py` | a running Home Assistant (websocket registries, its MCP server), and a throwaway one in Docker |
| `home_loop.py` | the three tools (discover, call, report) as a library and a shell |
| `worldmap.py`, `workspace.py` | the home as the semantic world's map by name; the generator of `workspaces/named` (the big SITL's) |
| `cases.py`, `test_homeloop.py` | the cases, over whatever home is discovered; the tests on the fake homes |

## Running

```sh
python3 sitl/homeloop/home_loop.py --fake sitl/homeloop/homes/house.yaml       # the shell: discover, call, report, find, vacant
python3 sitl/homeloop/cases.py --fake sitl/homeloop/homes/house.yaml --all
python3 -m pytest -q sitl/homeloop/test_homeloop.py

python3 sitl/homeloop/rig.py up DIR            # a throwaway Home Assistant on 127.0.0.1:8124 (Docker), never the house's
python3 sitl/homeloop/cases.py --ha http://127.0.0.1:8124 --token DIR/token
python3 sitl/homeloop/rig.py down DIR
```

`metisc` is `$METISC` or the sibling `perotheia-packages/metis-lang/src/metisc`; `metis` (metispy) is the Python's.

```
home> call ground_living_room_light on
done: turn_on  "I turn Living room light on."
  mcp light.turn_on light.living_room_light {} -> {"success": true}
home> call ground_living_room_air_conditioner set temperature 22
done: set  "I set Living room air conditioner."
  mcp climate.set_temperature climate.living_room_air_conditioner {"temperature": 22} -> {"success": true}
home> call ground_living_room_air_conditioner set temperature 40
invalid: -  "temperature is between 16 and 30"
home> call ground_garage_door stop
refused: stop_lacks  "Garage is not something I can stop midway."
home> call no_such_lamp on
refused: on_absent  "I can't: there is no such device in this home."
home> find garage door
ground_garage_door
home> vacant ground_living_room
done: vacant_off  "Nobody has been in Living room for a while: I turn Living room light off."
  mcp light.turn_off light.living_room_light {} -> {"success": true}
```

## What ran (2026-12-12; metis-lang 3681891, metispy 2a957cf, Home Assistant 2026.11.3)

| home | floors, rooms, devices, settings | ground events | build | cases | wrong |
|---|---|---|---|---|---|
| `homes/house.yaml` (fake in the process) | 2, 7, 21, 2 | 458 | 15 ms | 279 | 0 |
| `homes/flat.yaml`, `homes/one_floor.yaml` | 0 or 1, 2, 3, 0 | 76 | 9 ms | 52 each | 0 |
| `homes/empty.yaml` | 0, 0, 0, 0 | 15 | 6 ms | 8 | 0 |
| the throwaway Home Assistant (`rig.py`: the fake integration, its real registries and MCP server) | 2, 5, 16, 2 | 349 | 7 ms | 215 | 0 |

The cases, each with its control: every device's every capability (on, off, each level, each mode, open, shut,
stop, play, pause, each setting), the same wish again (refused, nothing called), a value out of the entity's bounds
(not asked), the same value past the carrier's check (Home Assistant refuses it and it is said, or keeps it within
its bounds), a wish the device cannot take and a device the home does not have (refused by a rule, nothing called),
a vacant room (its lights off by the static topology, another room's stay on), a second discovery (the same names
and instance), a device renamed in Home Assistant (a new name, the same registry entry; the old name is no device),
and on the fake: a device unavailable, one that takes the call and does not move, one added. The control of the
cases themselves: a carrier that calls the wrong service fails them (`test_the_cases_can_fail`).

## In the big SITL (`workspaces/named`)

The reference house's instance is also a composition of its own (`workspaces/named/domains`: the member `home` and a
director), run by `sitl/loop.py` with the real semantic world: `python3 sitl/homeloop/workspace.py` writes the
instance, the home's map and the world's map by name; `sitl/run.sh workspaces/named/scenarios/<name>.yaml` runs one.

| scenario | what happens | by |
|---|---|---|
| `light-on-by-name` | on (called, read back after 3 s), on again (`on_already`, nothing called), off | `ground_kitchen_ceiling_light` |
| `deaf-light` | the call is taken, no reading follows: the world's surprise `upper_bedroom_lamp.power` after 15 s | the world's prediction by name |
| `vacant-kitchen` | the kitchen's two lights go off when it has been vacant 600 s; the living room's stays on | the static `in(device, room)`, the room's presence sensor |
| `no-such-device` | `on_absent(no_device)`, `open_lacks(ground_kitchen_ceiling_light)`: nothing called | the standing member, the static `lacks` |

All four are in `sitl/baseline.json`; the image is `workspaces/named/domains/image.golden` (certify.sh step 1).
What it carries is lights and presence: the world has no state for the other kinds yet (HOME-MODEL.md §10 step 4).

## What the running Home Assistant showed that the fake had hidden

- **A cover that cannot stop midway** (`cover.stop_cover`: "does not support action"). Stop is its own capability
  now (`halt`: Home Assistant's STOP feature), refused by a rule where the device lacks it.
- **A value past its bounds is not always refused**: the water heater took 76 and kept 75. The carrier's own check
  (the entity's bounds) is what refuses; Home Assistant's answer is not relied on.
- **The fake integration's heater advertised a heat mode it did not take** (fixed in `evaluation/homebench/ha`).
- **A device named with its room twice** ("Garage garage door"): the name drops the room as often as it is said.
- **metispy could not ground a declared predicate with no fact** (an empty home's tables; `metisc` could): fixed in
  metispy 2a957cf.

## Not covered (stated, not hidden)

- The ontology's gate (a door is a lasting deed: consent) is not in this loop: it judges the deed before the rules,
  as today. The table kind → class (HOME-MODEL.md §3) is not written yet.
- Presence is a stand-in here (`vacant ROOM` asserts the reading); in the big SITL it is the room's own presence
  sensor through the semantic world. Other sensors are listed as not modelled.
- Words are generated and checked for presence only; which name a person's words mean is interpretation's.
- A lock, a vacuum, a valve, a siren have no kind yet: they are listed under "not modelled", never dropped silently.
- An unavailable or a deaf device, and a device added, run on the fake only (the fake integration has no such switch).
