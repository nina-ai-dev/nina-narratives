# named: the home from discovery, in the big SITL

**EXPERIMENT (2026-12-12): not deployed, in no machine's composition.** The design is `methodology/HOME-MODEL.md`
(§9, "In the big SITL"); the closed loop it grew from is `sitl/homeloop/`.

One member, `home`, under a director of its own: the closed loop's package (`sitl/homeloop/home_devices.llp`: no
device, no room in it), one image for every home. The home is the semantic world's: a scenario's first event
(`discovered`) brings the reference house (`sitl/homeloop/homes/house.yaml`, made up) as its provider finds it, and
the world names it (`ground_kitchen_ceiling_light`). A matter carries its subject; a fired rule is a deed on it.

| path | what | made by |
|---|---|---|
| `domains/home/home.llp` | the member: the package with what the composition asks of its members | by hand |
| `domains/home/home_devices.llp` | the closed loop's package (a link: an include is read beside its member) | `sitl/homeloop/` |
| `domains/home/domain.yaml` | the frame's beliefs and levels and the commands, as `sitl/homeloop/domain.yaml` has them | by hand (a test compares) |
| `domains/director/`, `shared/`, `iface/`, `composition.yaml` | the composition around it | by hand |
| `domains/image.golden` | the composition's image (certify.sh step 1), the same for every home | `metisc build` |
| `world/home.map.json` | the semantic world's genesis: no room, no light | by hand |
| `world/house.discovered.json` | what the provider finds in the reference house, and its first readings | `python3 sitl/homeloop/discover.py sitl/homeloop/homes/house.yaml` |
| `world/contracts/home.yaml` | the family `home`: its deeds over `homeassistant__call_action`, the occurrences it takes | by hand |
| `scenarios/*.yaml` | six scenarios (see `sitl/homeloop/README.md`) | by hand |

    sitl/run.sh workspaces/named/scenarios/vacant-kitchen.yaml
    python3 sitl/regress.py workspaces/named/scenarios/*.yaml

A test (`sitl/homeloop/test_homeloop.py`) holds `house.discovered.json` and the manifest to the closed loop's.
