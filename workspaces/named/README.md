# named: the home by name, in the big SITL

**EXPERIMENT (2026-12-12): not deployed, in no machine's composition.** The design is `methodology/HOME-MODEL.md`
(§9, "In the big SITL"); the closed loop it grew from is `sitl/homeloop/`.

One member, `home`: the reference house (`sitl/homeloop/homes/house.yaml`, made up) as an instance of the lifted
domain `sitl/homeloop/home_devices.llp`, with a director of its own. Rooms and devices are named for their floor,
their room and what they are (`ground_kitchen_ceiling_light`); nothing is numbered and no pool is bound, in her rules
or in the semantic world's map.

| path | what | made by |
|---|---|---|
| `domains/home/home.llp`, `home.map.json` | the instance; the home by name with its registry ids | GENERATED: `python3 sitl/homeloop/workspace.py` |
| `domains/home/home_devices.llp` | the lifted domain (a link: an include is read beside its instance) | the generator |
| `domains/director/`, `shared/`, `iface/`, `composition.yaml` | the composition around it | by hand |
| `world/home.map.json` | the semantic world's map: rooms and lights by name, each room's presence sensor | GENERATED |
| `world/contracts/home.yaml` | the family `home` and its commands over `homeassistant__call_action` | by hand |
| `scenarios/*.yaml` | four scenarios (see `sitl/homeloop/README.md`) | by hand |

    python3 sitl/homeloop/workspace.py --check                 # the generated files are current
    sitl/run.sh workspaces/named/scenarios/vacant-kitchen.yaml
    python3 sitl/regress.py workspaces/named/scenarios/*.yaml

A test (`sitl/homeloop/test_homeloop.py`) holds the generated files to what the reference house gives.
