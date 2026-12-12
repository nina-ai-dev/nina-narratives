# The home model: Home Assistant's entities in the hard domain, by name, with no slots

**Status: DESIGN (nina-controller, 2026-12-12). Nothing here is in a composition yet.** The steps are §10: this
document, then a closed-loop SITL (§9: built and run, `sitl/homeloop/`, on fake homes and on a running Home Assistant;
its results are in `sitl/homeloop/README.md`), then the big SITL. What the closed loop validates is the naming, the
mapping and the loop itself for the ten kinds below; her deployed packages are not lifted yet. The measurements in
§2, §7 and §8 were taken on the deployed images and on an experiment compiled with `metisc`; the commands are in §11.

The maintainer (2026-12-12):

> The modeling should be one-to-one to the home domain on Nina: concrete devices, but abstract naming and abstract
> apartment topology discovery as it is lifted in Home Assistant. […] The main approach is to have entities like room,
> lights and TV attributed to the floor, and this combined name entering the hard domain. We don't use slots. It's
> mostly impossible to map them, and also it leads to explosion in domain logic. […] Now you have a concrete entity
> model in Home Assistant, but I don't see in Home Assistant any enumeration for the devices. Revisit the abstract
> model and rebuild it in domain logic.

And, the same day: "check if some other domain uses enumeration and if it can be reduced. Lately the domain model
grows quite significantly […] this could be caused simply by using enumeration, and the Cartesian relationship to the
rule." §8 is that audit.

## 1. In one page

- **The abstract model is Home Assistant's own**: a home has floors, a floor has rooms (areas), a room has devices, a
  device has entities, and an entity holds state. Nothing in it is numbered.
- **A device enters her rules under one name**, built from where it is and what it is: `upper_bedroom_light`,
  `garage_door`. The name is a constant of an abstract Metis type. There is no `l7`, and no table that maps a home onto
  a fixed pool.
- **Her rules are lifted** (spec 12, RDDL's domain and instance): the domain files say `types (floor room device
  setting)` and are written over variables, as most of them already are. **The home is the instance**: one generated
  file with the names and the topology as static facts (`in(upper_bedroom_light, upper_bedroom)`).
- **Static topology guards the grounding.** A rule that joins a device and its room grounds once per device, not once
  per device and room. Measured: a home of 84 devices is 938 ground events; today's home image is 221,604 for a
  handful of devices.
- **Rules are per capability, not per appliance.** Home Assistant's entity model says what a device can do (on and off,
  a level, a mode, open and close, play and pause). One rule family per capability serves every kind of device; a kind
  has rules of its own only where it has a policy of its own (a light goes off in a vacant room; a door is lasting).
- **The image is the home's.** It is built on the machine when the topology changes, in milliseconds. What is
  certified is the lifted domain against reference homes, not one image for every home.

## 2. What is wrong today (measured)

The home's rules were written for "one image serves every home" (nina-household-plugin `domains/shared/home_map.llp`,
2026-11-29): a fixed pool of slots that discovery binds.

    type room {r1 .. r8 rx}.     type light {l1 .. l16 lx la}.     type unit {u1 .. u8 ux ua}.     type tv {t1 .. t4 tx}.

| consequence | where it shows |
|---|---|
| A home must fit the pool. | HomeBench's households have more rooms than 8: their lights had no room and no name (" light: off"; metis-worlds 338aae6 only patched the name). Their other devices (climate, covers, humidifiers, players) have no pool at all: they are "unknown devices", and 34 of the benchmark's 35 attributes were out of her reach. |
| The mapping is a second model. | Discovery (nina-ha-plugin `discover/`, 914 lines) spends much of its logic on binding: a slot once given stays, free slots, what does not fit, the previous map. That logic is about the pool, not the home. |
| The topology is dynamic. | A pool cannot know where `l7` is, so the host publishes `light_in(l7, r2)` as a reading every beat, and rules read it with `$`. A reading cannot prune the grounding (only a static `bwd` fact can: spec 00 §5), so every rule over a light and a room grounds over all 18 × 9 pairs. |
| Standing members multiply. | Each type carries its wildcards (`lx` not in the home, `la` named without its room, `rx`), and each rule over the type grounds for them too. |
| Per-slot boilerplate. | `#init light_swept(l1, home) 1` … sixteen times, in every package that keeps a latch. |

The size of it, in the image deployed on Pascal (`home.image.v-250a23330b94`):

| member | ground events | its largest rules |
|---|---|---|
| director | 168,748 | `not_on_a_guess` 33,948 = deed 23 × class 82 × quality 6 × level 3 |
| lights | 19,867 | `fan_night_except_light` 4,896 = light 16 × light 18 × room 9 × mode 2 |
| glow | 15,922 | `mood_glow_change` 11,664 = old mood × new mood × old genre 18 × new genre 18 |
| music | 13,639 | `mood_switch` 11,664, the same product |
| air, comfort | 1,220 and 1,110 | unit × room fans (180 and 90 a rule) |
| the other eight | 1,098 together | |
| **the image** | **221,604 (89 MB on disk)** | |

The lights member alone, with its two real lights, is 21 times the whole lifted home of 84 devices (§7).

## 3. The abstract model, one to one with Home Assistant

Home Assistant's model (its developer documentation: `core/entities`, `core/integrations/device-registry`,
`architecture/core/registries`) is the interface. Hers is the same model under her own type names.

| Home Assistant | holds | hers | in Metis |
|---|---|---|---|
| floor (floor registry) | a level of the building; an area has a `floor_id` | **floor** | abstract type `floor` |
| area (area registry) | a room, with aliases | **room** | abstract type `room`; fact `on(room, floor)` |
| device (device registry) | one appliance: identifiers, name, manufacturer, model, its area | **device** | abstract type `device`; fact `in(device, room)` |
| entity that is the device's main feature (name `None`) | the appliance's state and its services | the device itself | facts `is(device, device_kind)`, `can(device, capability)` |
| entity that is a setting of the device (`EntityCategory.CONFIG`, a `number` or `select`) | one adjustable value | **setting** | abstract type `setting`; fact `of(setting, device)` |
| entity domain + device class (`light`; `cover` + `garage`) | what the appliance is | **kind** | closed type `device_kind`, Home Assistant's vocabulary |
| supported features and the domain's services | what it can do | **capability** | closed type `capability` |
| state and attributes (the state machine) | what is true now | readings | `pred`s over `device`, published by the world |
| registry ids (`device.id`, an entity's `unique_id`) | identity that survives a rename | the binding | the home's map only: never in a rule |

Three things are **closed** vocabularies, because Home Assistant publishes them and they are the same in every home:
`device_kind`, `capability`, and what a reading can say. Four things are **abstract**, because only a home knows its own:
`floor`, `room`, `device`, `setting`.

**kind** is the entity domain, refined by the device class where the domain has one. No kind is an appliance's trade
name: an air purifier is a `fan` and an aroma diffuser is a `switch` with settings, because that is what Home
Assistant says they are.

    type device_kind {light climate fan humidifier dehumidifier shade door water_heater player switch}.

(The type is `device_kind`, not `kind`: a composition's types are one namespace across its members, and `kind` is the
director's, the kinds of atom it routes. `metisc build` refused the first name: I6.)

A sensor is no device: it is a reading (of its device, or of its room), listed by discovery until readings by name
are modelled. One reading is modelled already: a room's presence sensor (a binary sensor of the occupancy, presence
or motion class in its area) is the room's own, the `nobody(room)` of the rules. One Home Assistant device with several main features (a ceiling fan with its light) is as many of her
devices, the second named by its entity's own name (`…_ceiling_fan`, `…_ceiling_fan_light`); an entity with no device
(a helper) is a device named by its own name.

**capability** is what a rule can be asked to do with a device, read from the entity's supported features:

| capability | Home Assistant | the deed (ontology/meaning/BRIDGES.md) |
|---|---|---|
| `power` | `turn_on`, `turn_off` | begin, end |
| `level` | a number the domain sets: brightness, target temperature, target humidity, position, percentage, volume | set (a value: the payload) |
| `mode` | an option among options: HVAC mode, preset, fan mode, swing, operation mode | set (an option: the payload) |
| `motion` | `open_cover`, `close_cover` | begin, end; open, shut for a door |
| `halt` | `stop_cover`, `media_stop`: it can stop midway (a feature of its own in Home Assistant: the closed loop met covers that open and close and cannot stop) | pause |
| `playback` | `media_play`, `media_pause` | begin, pause, resume, end |

A value never enters the rules. As today, the rules decide whether and the host does what with the payload; the
host checks the value against the entity's own bounds and options, which Home Assistant gives, before the wish is
asked of the rules: Home Assistant's own answer is not relied on (the closed loop met a water heater that took 76
and kept 75). Which level or mode is meant is said in Home Assistant's own attribute names (`brightness`,
`temperature`, `hvac_mode`, `fan_mode`): discovery lists them for each device.

The deed's class comes from the kind, by one static table, the bridge as data: `serves(kind, class)`, e.g.
`serves(light, lighting)`, `serves(shade, shading)`, `serves(door, door)`, `serves(player, play)`,
`serves(dehumidifier, dehumidifying)`. Kinds her ontology has no class for use the plugin's own classes
(`humidifying`, `water_heating`: nina-ha-plugin `ontology.yaml` `classes:`, judged as their parent).

## 4. Naming

A name is the device's place and what it is, in Home Assistant's own words, as one Metis identifier.

    name := [floor "_"] room "_" device          e.g.  upper_bedroom_light,  ground_kitchen_extractor_fan
    room := [floor "_"] area                      e.g.  upper_bedroom
    setting := name "_" entity                    e.g.  ground_living_room_diffuser_intensity

1. **Each part** is the registry's name (the user's own name for it first: `name_by_user`), lower-cased,
   transliterated to ASCII (`Bucătărie` → `bucatarie`), every run of other characters one `_`, no `_` at either end. A
   name that would begin with a digit, or that is a word of the rules (`light`, `on`), takes its type's word in front
   (`room_2nd_bedroom`, `device_light`); with a floor in front it needs none (`upper_2nd_bedroom`).
2. **The floor part is left out** when the home has one floor or none (a flat's names are `bedroom_light`), and for
   an area on no floor.
3. **The device part does not repeat the room.** Home Assistant's devices are often named with their area ("Living
   room light" in the area Living room): a device part that begins with the room's words loses them, as often as
   they are said (`living_room_light`, not `living_room_living_room_light`; "Garage garage door" is `garage_door`
   in the garage). A device named exactly as its room takes its kind's word (`ground_garage_door`). A device with no
   area is in the standing room `nowhere` and its name is its own words alone.
4. **Uniqueness.** Two devices that come to the same name in one room are told apart by the words their names differ
   in; only if they have none, by `_2`, `_3` in the registry's order, and discovery reports it as a naming finding: a
   home with two devices nobody can tell apart needs a name, not a number.
5. **Stability.** The name is derived; the identity is Home Assistant's registry id. The home's map keeps
   `name ↔ registry id`. Renaming a device in Home Assistant renames it here: the instance is generated again, and the
   world's entry is carried over by its registry id, with its history.
6. **What a person says** stays what it is today: words. A name's words are the area's name and aliases, the device's
   name, and the kind's common words; her cards' handles are generated from the instance, as they are generated from
   the map now. The model is given names and words, never a registry id.
7. **Standing members.** Each abstract type gets one generated member for what was named and is not in the home
   (`no_device`, `no_room`), so "there is no such light" stays a refusal of her rules, said in their words and logged.
   "Which one?" is no member: a name that several devices answer to is settled before the rules, by interpretation.

Naming is checked, not hoped (§9): every name is a valid identifier, unique, the same on a second discovery, and
leads back to its one Home Assistant device.

## 5. The mapping to Metis

**The lifted domain** (the package, the same for every home):

    catalog home_devices 1.
    types (floor room device setting).
    type device_kind {light climate fan humidifier dehumidifier shade door water_heater player switch}.
    type capability {power level mode motion halt playback}.
    bwd on(room, floor).        bwd in(device, room).       bwd of(setting, device).
    bwd is(device, device_kind).  bwd can(device, capability).   bwd lacks(device, capability).
    bwd absent(device).         bwd unset(setting).           % the standing members: named, and not in this home

    pred is_on(device) : home.  pred is_off(device) : home.  pred ok(device) : home.  pred missing(device) : home.
    pred cmd_on(device) : home. pred cmd_set(device, capability) : home.   …

    %% I turn {D} on.
    turn_on [dyn] : cmd_on(D) * is_off(D) * $ok(D) * can(D, power) -o is_on(D) * done(on).
    %% {D} is not something I can turn on.
    on_lacks [dyn] : cmd_on(D) * lacks(D, power) -o refused(on).
    %% I can't: there is no such device in this home.
    on_absent [dyn] : cmd_on(D) * absent(D) -o refused(on).
    %% Nobody has been in {R} for a while: I turn {D} off.
    vacant_off [dyn] : $nobody(R) * in(D, R) * is(D, light) * is_on(D) * $ok(D) -o is_off(D) * auto_off(D).

(The file is `sitl/homeloop/home_devices.llp`: 45 rules, every wish answered by one of them. An `include` is read
from the including file's directory, so the instance is built beside a copy of the lifted source.)

**The instance** (generated by discovery, the home's own):

    catalog home 1.
    include "home_devices.llp".
    type floor {ground upper}.
    type room {ground_kitchen upper_bedroom no_room}.
    type device {ground_kitchen_light upper_bedroom_light upper_bedroom_air_conditioner no_device}.
    on(ground_kitchen, ground).              on(upper_bedroom, upper).
    in(upper_bedroom_light, upper_bedroom).  is(upper_bedroom_light, light).
    can(upper_bedroom_light, power).         can(upper_bedroom_light, level).
    lacks(upper_bedroom_light, motion).      absent(no_device).

What changes in the rules, and what does not:

| today | becomes |
|---|---|
| `type light {l1 .. l16 lx la}` and three more pools | `types (floor room device setting)`, completed by the instance |
| `$light_in(L, R)`, `$unit_in`, `$tv_in`, `has_unit`, `no_unit`: readings every beat | `in(D, R)`, `is(D, K)`: static facts, guards |
| one package's rules per appliance (`light_on`, the unit's, the TV's) | one rule family per capability, guarded by `can(D, …)`; a kind's own policy rules guarded by `is(D, kind)` |
| `lx`, `la`, `ux`, `ua`, `tx`, `rx` | `no_device`, `no_room`; "which one?" settled by interpretation |
| `#init light_swept(l1, home) 1` × 16 | generated with the instance, one line per device that has the latch |
| a scene's exception as a second light variable (`L <> E`) | a mark on the device (`excepted(D)`): one variable |
| the rule bodies (`cmd * state * $ok -o state' * done`) | unchanged |

**The world** (metis-worlds semantic-world `home`): entries keyed by name, each with its kind and capabilities from the
map; its ports are per capability (`power(D)`, `level(D)`, `mode(D)`), not per appliance. A provider's devices keep
their `source` (the plugin-health work is unchanged).

**The host** (metis-runtime `internal/host/home.go`, nina-ha-plugin's device carrier): a fired command names the
device; the map gives the registry id and the entity; the capability and the payload give the Home Assistant service.

## 6. The image is the home's

Today `image.golden` pins one image for every home. With the home as the instance:

- **Discovery writes the instance** beside the map, and the composition is compiled and linked on the machine
  (`metisc`, `metisc --link`). It happens when the topology changes (a registry event from Home Assistant, a plugin
  installed), not on a beat. §7: milliseconds for the home's own package.
- **Identity**: the image's hash covers the lifted sources and the instance. The map records the instance's hash; a
  Nina that starts with a map whose instance is not the image's builds it again.
- **Certification** is of the lifted domain: its sources' hash is pinned, and it is certified against reference
  instances (an empty home, a flat, a house of two floors, a HomeBench-size household), each with its golden.
- **A machine with no compiler** (Nina Pocket) is the open decision (§12): its home is empty unless a plugin brings
  devices.

## 7. What the grounding costs (measured)

The experiment (§11): the lifted domain of §5 with nine rules (on, off, set, their refusals, `vacant_off`), an
instance generated for a home of rooms × devices with six kinds, compiled with `metisc --wire`.

| home | devices | ground events | wire | time | memory |
|---|---|---|---|---|---|
| 5 rooms × 4 | 20 | 225 | 34 kB | < 10 ms | 7 MB |
| 14 rooms × 6 (HomeBench's size) | 84 | 938 | 143 kB | < 10 ms | 8 MB |
| 40 rooms × 8 | 320 | 3,600 | 557 kB | 40 ms | 9 MB |

About eleven events per device, linear, because every rule's variables are tied by a static fact. That was the
first experiment, of nine rules. The closed loop's domain (45 rules, six capabilities, settings, the refusals) grounds
458 events for the 21 devices of its reference house (15 ms), 349 for the 16 of the running Home Assistant, 76 for a
flat of three, 15 for an empty home; twenty times the devices stay under twenty times the events (a test).

## 8. Enumeration elsewhere: the audit

The same cause is in other members, in three forms. Each has a known cure in the language as it is.

| form | where | the product | the cure | expected |
|---|---|---|---|---|
| **A pair of closed types with no static guard.** A rule over a deed and a class grounds for all 23 × 82 = 1,886 pairs; only 194 are pairs where the deed applies to the class. | director (the ontology's `pursuit`, `security`, `activity`): `not_on_a_guess` 33,948, `not_a_yes`, `not_an_always`, `not_a_no` 16,974 each, `declined` 11,316; `unwant` 6,724 = class 82 × class 82 | deed × class × … | the guard the `agency` rules already carry: `applying(D, K)` (a `bwd` table). For class × class: a static table of the pairs that can be (`wanted_for`'s extent). | about a tenth: 1,886 → 194 pairs |
| **A pool and its topology as readings.** | lights: the `fan_*_except_*` rules, 14,400 of 19,867; air and comfort: unit × room | light × light × room × mode | §5: names, static `in`, the exception as a mark | linear in the home's devices |
| **Before and after in one rule.** A change from one member to another grounds the square of the type. | music `mood_switch` and glow `mood_glow_change`: 11,664 each = old mood × new mood × genre 18 × genre 18; `something_else`, `switch`, `reglow`: genre 18² | type² (× type²) | two rules through one neutral fact: end what plays, whatever it is (18), then begin what is wanted (18 × the moods that pick it) | 11,664 → a few hundred |

The rules named in this table are about 141,000 of the home image's 221,604 events. The live image (68,284) has the
same lights, glow and music members; the planner's image (`ontology/plan`, 168,298) is not broken down here. The audit
is by ground event names in each member's
`sidecar.json`; the cures are proposals, to be measured one by one, each a change to rules that goes through this
repository's loop.

The rule for new rules, from this: **every variable of a rule is tied to another by a static fact, or it is alone.**
A rule with two free variables of closed types grounds their product; `metisc --cost` and the audit script of §11
show it before it ships.

## 9. The closed loop (the first test)

**Built and run (2026-12-12): `sitl/homeloop/`, its README the report.** 279 cases on the reference house, 52 on a
flat with and without its one floor, 8 on an empty home, and 215 on a running Home Assistant (2026.11.3, the fake
integration, its real registries and MCP server): none wrong. The running one showed what the fake in the process had
hidden (a cover that cannot stop midway, a value clamped and not refused, a room said twice in a device's name, the
fake integration's heater advertising a mode it did not take), and the empty home a fault in metispy's grounder
(fixed, metispy 2a957cf).

A limited SITL that closes the loop through Home Assistant's MCP server and her domain, with no model in it:

    fake Home Assistant  ──registries──►  discovery  ──►  map + instance (names)  ──►  metisc  ──►  the home's rules
          ▲   (the homebench integration:                                                              │
          │    devices, entities, areas, floors)                                                       ▼
          └──── MCP: the service on the entity  ◄── the carrier (name → entity, capability → service) ◄── a fired command
          │
          └──── state  ──►  readings (by name)  ──►  the rules' next beat  ──►  the report

- **The fake** is `evaluation/homebench/ha` (6be51e9: one config entry, a device per appliance in the device registry,
  its entities named after it, areas), with floors added, in a throwaway Home Assistant, never the house's.
- **Tools, from a REPL or a script**: `discover` (the home as names: floors, rooms, devices, kinds, capabilities),
  `call` (a command on a name: asserted to the rules, the fired rule carried out over MCP), `report` (each name's
  state as Home Assistant has it, and as the rules have it).
- **Cases**, each with its control: every kind and capability once (on, off, a level, a mode, open, shut, play, pause);
  a device not in the home (refused by a rule); a device that does not answer (refused, and nothing called); a value
  Home Assistant refuses (not done, and said so); a vacant room's light off (the static `in`); a second discovery
  (the same names); a device renamed in Home Assistant (a new name, the same entry); a device added (a new instance,
  the others untouched); two floors and one (the floor part there and gone).
- **Naming checks**, on every discovery: a valid identifier, unique, no room repeated, the floor rule, a round trip
  name → registry id → name, and the words of each name.
- **Measures**: ground events and build time of the real lifted packages for each reference home.

### In the big SITL (built and run, 2026-12-12)

The same instance runs under this repository's own loop (`sitl/loop.py`: metis-agent's `Live` on a linked image, the
semantic world of metis-worlds, the world contracts, the adapters, `sitl/regress.py`'s baseline), as the composition
`workspaces/named`: one member, `home`, the reference house's instance, under a director of its own.

- **The world's map is by name.** `sitl/homeloop/worldmap.py` writes the map the Go world takes (`home.Map`): its
  rooms and lights are keyed `ground_kitchen`, `ground_kitchen_ceiling_light`. The world's keys were never bound to
  a pool; only her rules' types were. No change to metis-worlds was needed for rooms, lights and presence.
- **One contract**, `workspaces/named/world/contracts/home.yaml`: the family `home` reads `ok missing is_on is_off
  nobody`, and its two commands carry `turn_on`, `turn_off` and `vacant_off` as Home Assistant's own
  `homeassistant__call_action {action: "<domain>.turn_on", target: {entity_id}}`, the tool the closed loop used
  against the running Home Assistant.
- **Four scenarios**, in the baseline: a light on, on again (the rule says it is on, nothing is called) and off, by
  name; a light that takes the call and does not move (the world, which predicted the light on by its name, raises
  its own surprise after 15 s); a kitchen left vacant (its two lights off through the static `in`, the living
  room's stays on); a device the home lacks and a wish a device cannot take (each refused by a rule, nothing
  called).
- **What it does not show.** The world tracks lights and presence; every other kind (a shade, a player, a climate
  device, a setting) is in the map's `devices` for the carrier and has no state in the world: generic devices by
  name in metis-worlds are step 3's remaining part. The person's words do not enter: the scenarios say the atom
  (`cmd_on(ground_kitchen_ceiling_light)`); which name the words mean is interpretation's, with the words discovery
  gives each name. Her ontology's gate is off in these scenarios.

## 10. Steps

1. **This document.**
2. **The closed loop** (§9), in `sitl/homeloop/`: the lifted domain, the instance generator, the naming, the three
   tools, the cases. Nothing deployed changes.
3. **The big SITL** (§9, built and run): the named home as a composition under `sitl/loop.py`, the world's map by
   name, lights and presence through the real semantic world, four scenarios in the baseline, its image certified.
4. **The world and the host** by name for every kind (metis-worlds `home`: generic devices; metis-runtime's home
   host; nina-ha-plugin's discovery and carrier): behind the closed loop's cases.
5. **Her packages lifted** (lights, air, comfort, scenes, the fans of a scene's wish) and the new capability rules,
   through this repository's loop (`sitl/regress.py`, the real-Nina SITL); the slot pools and the wildcards retired.
   HomeBench's targeted subsets (`mine.py --vs`), then the deployment.
6. **The audit's cures** (§8), one by one, each measured.

`ha_device` (nina-ha-plugin `ha/device-tool`) is retired by step 5: a tool that reaches Home Assistant by its own
names beside her rules is the wrong shape. Its checks (a refused service is no done; a kind by Home Assistant's own
model) move into the carrier.

## 11. How the numbers were taken

- The deployed image: for each member, `grep -c '^E' members/<m>/ground.wire`; the rules and their variables from the
  event names in `members/<m>/sidecar.json` (`rule[X=c,…]`).
- The applying pairs: `ontology/providers.py`'s `ontology()` and `applies()` over every deed and class: 194 of 1,886.
- The experiment: a lifted file as in §5 and a generator of instances (rooms × devices), `metisc --wire`, the count of
  `E` lines, `/usr/bin/time`. metis-lang 3681891. It will be committed with step 2.

## 12. Open, for the maintainer

1. **A machine with no compiler.** Nina Pocket cannot run `metisc` today. Either the compiler is built for it, or a
   Nina on a host builds the phone's image, or the phone keeps an empty home until one of those. Suggested: the empty
   home first; decide when a plugin brings devices to a phone.
2. **Certification by reference homes** (§6) replaces "the image is `image.golden`'s" at start. Suggested: yes, with
   the lifted sources' hash pinned and the instance's hash in the map.
3. **A rename renames** (§4.5). The alternative is a name fixed at first discovery, which drifts from what the person
   calls it. Suggested: rename, the entry carried by its registry id.
4. **Kinds stay Home Assistant's** (§3): a purifier is a fan. Suggested: yes; a household that needs finer kinds labels
   them in Home Assistant, and labels can become facts later.
