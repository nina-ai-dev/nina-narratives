# The home model: the home from discovery, in the semantic world; her rules name no device

**Status: DESIGN, partly built (nina-controller, 2026-12-12). Nothing here is deployed.** Built and run: the semantic
world's part (metis-worlds `libs/semantic-world/go`, 1e1720d: the discovered home, the subject, the deed, the mark,
the occurrence; its `DESIGN.md` §11), the closed loop (`sitl/homeloop/`, §9) and the big SITL's workspace
(`workspaces/named`, §9), and her running host (metis-runtime `metishome/subject.go`; nina-live branch
`subject/running-host`: §10 step 5), the providers' discovery message (§10 step 6), and the first slice of her
packages (§10 step 7: her member `devices` in place of the lights, the scenes' light sweep through the world; branches,
not deployed). Her other packages still use the slot pools of §2. The steps are §10; the numbers' commands are §11.

The maintainer (2026-12-12):

> The modeling should be one-to-one to the home domain on Nina: concrete devices, but abstract naming and abstract
> apartment topology discovery as it is lifted in Home Assistant. […] The main approach is to have entities like room,
> lights and TV attributed to the floor, and this combined name entering the hard domain. We don't use slots. It's
> mostly impossible to map them, and also it leads to explosion in domain logic. […] Now you have a concrete entity
> model in Home Assistant, but I don't see in Home Assistant any enumeration for the devices. Revisit the abstract
> model and rebuild it in domain logic.

The same day: "check if some other domain uses enumeration and if it can be reduced. Lately the domain model grows
quite significantly […] this could be caused simply by using enumeration, and the Cartesian relationship to the
rule." §8 is that audit.

And, on this document's first version, which compiled an image for each home: "All machines have no compiler, so you
have to do the discovery model through the semantic world and abstract it in the rules. […] The semantic world is
exactly the case when we can handle the home from discovery." §5 to §7 are that design; the compiled instance is
gone.

## 1. In one page

- **The abstract model is Home Assistant's own**: a home has floors, a floor has rooms (areas), a room has devices, a
  device has entities, and an entity holds state. Nothing in it is numbered.
- **No machine compiles.** Her rules are one image, built once, the same for every home: 74 ground events. No
  device, no room and no floor is a constant of it.
- **The home is the semantic world's.** A provider tells the world what it found (one event, `discovered`); the world
  names each thing (`upper_bedroom_lamp`), holds it with what it can do and what is believed of it, and reconciles
  the next discovery with it. A home changes by an event, never by a build.
- **Her rules see one subject at a time, in closed words.** A matter (a wish, something that happened) is about a
  subject: a device, a setting, a room, a floor, the home. The world frames the subject as beliefs whose keys are
  vocabulary every home shares (acts, kinds, states): "can any of it be turned on", "does any of it answer", "is all
  of it already so". The rules read the frame and decide.
- **The world carries the decision to the things.** A rule that fires is a deed on the subject; the world says which
  devices take it (those that can, answer, fit and are not already so), predicts each, and reads each back. The
  provider carries each order.
- **Six rules answer every wish**, for every kind of device and for one device or a whole floor. A kind has rules of
  its own only where it has a policy of its own (a vacant room's lights go off; they come back when someone does).
- **What she remembers about a thing is the thing's**, kept in the world as her mark on it ("I turned this one
  off"), never an atom of her rules.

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

The lights member alone, with its two real lights, is 331 times the whole image of §5, which serves every home (§7).

## 3. The abstract model, one to one with Home Assistant

Home Assistant's model (its developer documentation: `core/entities`, `core/integrations/device-registry`,
`architecture/core/registries`) is the interface. Hers is the same model under her own words.

| Home Assistant | holds | hers | where it lives |
|---|---|---|---|
| floor (floor registry) | a level of the building; an area has a `floor_id` | **floor** | an entry of the world |
| area (area registry) | a room, with aliases | **room** | an entry of the world, in its floor |
| device (device registry) | one appliance: identifiers, name, manufacturer, model, its area | **device** | an entry of the world, in its room |
| entity that is the device's main feature (name `None`) | the appliance's state and its services | the device itself | the entry's kind and what it can do; a variable of the world for each thing it can do |
| entity that is a setting of the device (`EntityCategory.CONFIG`, a `number` or `select`) | one adjustable value | **setting** | an entry of the world, in its device |
| entity domain + device class (`light`; `cover` + `garage`) | what the appliance is | **kind** | closed type `device_kind` of her rules, Home Assistant's vocabulary |
| supported features and the domain's services | what it can do | **capability**, asked for by an **act** | closed: the world's `Capabilities`; her rules' type `home_act` |
| state and attributes (the state machine) | what is true now | beliefs | the world's variables; her rules read them only through the frame (§5) |
| registry ids (`device.id`, an entity's `unique_id`) | identity that survives a rename | the entry's identity (source, uid) | the world only: never in a rule |

Two things are **closed** vocabularies in her rules, because Home Assistant publishes them and they are the same in
every home: the kinds and the acts (with the states a kind can be in: on, open, playing, paused). Floors, rooms,
devices and settings are **the home's own**: they are entries of the world and no type of her rules.

**kind** is the entity domain, refined by the device class where the domain has one. No kind is an appliance's trade
name: an air purifier is a `fan` and an aroma diffuser is a `switch` with settings, because that is what Home
Assistant says they are.

    type device_kind {light climate fan humidifier dehumidifier shade door water_heater player switch}.

(The type is `device_kind`, not `kind`: a composition's types are one namespace across its members, and `kind` is the
director's, the kinds of atom it routes. `metisc build` refused the first name: I6.)

A sensor is no device: it is a reading (of its device, or of its room), listed by discovery until readings are
modelled. One reading is modelled already: a room's presence sensor (a binary sensor of the occupancy, presence or
motion class in its area) is the room's own. One Home Assistant device with several main features (a ceiling fan
with its light) is as many of her devices, the second named by its entity's own name (`…_ceiling_fan`,
`…_ceiling_fan_light`); an entity with no device (a helper) is a device named by its own name.

**capability** is what a device can be asked to do, read from the entity's supported features; an **act** is the
asking.

| capability | Home Assistant | acts | the deed (ontology/behavior/meaning/BRIDGES.md) |
|---|---|---|---|
| `power` | `turn_on`, `turn_off` | `turn_on`, `turn_off` | begin, end |
| `level` | a number the domain sets: brightness, target temperature, target humidity, position, percentage, volume | `set` | set (a value: the payload) |
| `mode` | an option among options: HVAC mode, preset, fan mode, swing, operation mode | `set` | set (an option: the payload) |
| `motion` | `open_cover`, `close_cover` | `open`, `shut` | begin, end; open, shut for a door |
| `halt` | `stop_cover`, `media_stop`: it can stop midway (a feature of its own in Home Assistant: the closed loop met covers that open and close and cannot stop) | `stop` | pause |
| `playback` | `media_play`, `media_pause` | `play`, `pause` | begin, pause, resume, end |
| `value` | a setting's `number.set_value`, `select.select_option`, a switch | `set` | set |

A value never enters the rules. The rules decide whether; the value stays with the host as the payload, and the
world is told its text with the subject, so that the frame can say whether it fits the device's own bounds and
options, which the provider gives. Home Assistant's own answer is not relied on (the closed loop met a water heater
that took 76 and kept 75). A level that takes few values (a fan's speeds, a thermostat's steps) comes with them, and
the world orders the one nearest the value asked: a fan of two speeds asked 51 % is ordered 50, and reads back
there. Which level or mode is meant is said in Home Assistant's own attribute names
(`brightness`, `temperature`, `hvac_mode`, `fan_mode`): discovery lists them for each device.

The deed's class (for her ontology's gate) comes from the kind, by one table, the bridge as data: light → lighting,
shade → shading, door → door, player → play, dehumidifier → dehumidifying. Kinds her ontology has no class for use the
plugin's own classes (`humidifying`, `water_heating`: nina-ha-plugin `ontology.yaml` `classes:`, judged as their
parent). **Design only**: the closed loop and the big SITL's scenarios run with the gate off.

## 4. Naming

A handle is the thing's place and what it is, in the provider's own words. The world gives it (metis-worlds
`home/naming.go`), because the world is the one place where every provider's discovery meets and a handle must be
one thing across all of them.

    room    := [floor "_"] area                   e.g.  upper_bedroom
    device  := room "_" device                    e.g.  upper_bedroom_lamp,  ground_kitchen_extractor_fan
    setting := device "_" entity                  e.g.  ground_living_room_diffuser_intensity

1. **Each part** is the provider's name for it (the user's own name first: `name_by_user`), lower-cased, its letters
   folded to plain Latin ones (`Bucătărie` → `bucatarie`), every run of other characters one `_`, no `_` at either
   end. A part with nothing left is its type's word (`room`, `device`). A handle is no Metis identifier and need not
   be one: it never enters her rules.
2. **The floor part is left out** when the home has one floor or none (a flat's handles are `bedroom_light`), and for
   an area on no floor.
3. **The device part does not repeat the room.** Home Assistant's devices are often named with their area ("Living
   room light" in the area Living room): a device part that begins with the room's words loses them, as often as
   they are said (`living_room_light`, not `living_room_living_room_light`; "Garage garage door" is `garage_door`
   in the garage). A device named exactly as its room takes its kind's word (`ground_garage_door`). A device with no
   area is named by its own words alone.
4. **Uniqueness.** A handle is one thing across every provider. Two things that come to the same handle are told
   apart by `_2`, `_3` in the provider's order, and the discovery reports it as a finding: a home with two devices
   nobody can tell apart needs a name, not a number. (The reference house has two "Bedroom lamp" in one room.)
5. **Stability.** The handle is derived; the identity is the provider's (source, uid). Renaming a device at its
   provider renames it here: the entry is the same one, with its beliefs, its pending commands and its watches.
6. **What a person says** is words. The world knows what each thing is called by: its own name and aliases; its
   room's words before them ("upstairs bedroom thermostat"); the room's and the kind's words for a room's only
   device of the kind ("garage door"); the floor's words before a room's. A subject can be named by handle or by
   words. Words that several things answer to name none of them: "which one?" is settled before the rules, by
   interpretation, which is given the handles and their words and never a registry id.
7. **No standing members.** "There is no such light" is the frame's scope `none`, and a rule of hers refuses it in
   her words. There is no `no_device` and no wildcard.

Naming is checked, not hoped (§9): every handle is unique, the same on a second discovery, and under its room; a
setting is under its device; no room is said twice.

## 5. The mapping to Metis: the subject

The question the first version answered with a compiled instance: how do rules that were compiled before the home
was known decide about the home's own devices? The answer here: they never mention one. The home is data of the
semantic world, and a rule is about **the subject of the matter at hand**.

    provider (a plugin) ──discovered──►  the semantic world  ◄──state── provider
                                          │ names, entries, beliefs
        a matter: words, or what happened │
     host ──focus (subject, what, value)─►│──frame (level atoms over acts, kinds, states)──►  her rules (one image)
     host ◄──orders, left─────────────────│◄──act (the deed of the rule that fired)──────────  a fired rule
       │                                  │ predicts each device; reads it back; surprised if it did not move
       └──each order──► its provider

**What the provider tells** (`discovered`, one event each time it looked): its floors, its rooms (each with its
presence sensor, if it has one) and its devices with their settings. A device comes with its kind, what it can do,
how its state is read, its levels with their own bounds and its modes with their own options. The provider gives no
name and binds nothing. The world keeps each thing as an entry, declares a variable for each thing it can do, and
reconciles the discovery with what the same provider said before (§4.5). `sitl/homeloop/discover.py` stands in for
the Home Assistant plugin's part.

**The subject** (`focus`). Whoever brings a matter says what it is about, in Home Assistant's own target shape: one
device or setting, a room, a floor, the home; narrowed to a kind; with exceptions; and, for an act that sets
something, what and to which value. The host names it for a person's words; the world names it for what it saw
happen. There is one subject at a time: it is the home's attention.

**The frame.** What the world believes about the subject, as belief ports (spec 16) whose keys are closed
vocabulary. Her package reads each through a level of its own:

| her rules read | the world's port | says |
|---|---|---|
| `$scope(yes, none)` | `subject_scope(S)` | what was named is not in this home (else: device, setting, room, floor, home) |
| `$able(any, A)` | `subject_can(A)` | any of the subject's devices can take the act |
| `$reach(any, A)` | `subject_reach(A)` | … and any of those answers |
| `$fits(any, A)` | `subject_fits(A)` | … and the value fits any of those (its own bounds, its own options) |
| `$settled(yes, A)` | `subject_so(A)` | … and all of those are already as the act leaves them |
| `$is(any, on, light)` | `subject_is(V, K)` | any of its devices of the kind is on (open, playing, paused) |
| `$marked(any, turn_off)` | `subject_marked(A)` | any of its devices carries her mark of the act |

(The world also offers `subject_size`, `subject_holds(K)` and `subject_presence`; the package does not read them
yet.) A port is a share between 0 and 1; "any" is a level above nothing and "all" a level at the top
(`at: [0.000000001]`, `at: [0.999999999]`), so one device in a home of hundreds still counts.

**The rules** (`sitl/homeloop/home_devices.llp`, the whole of it):

    type device_kind {light climate fan humidifier dehumidifier shade door water_heater player switch}.
    type home_act {turn_on turn_off open shut stop play pause set}.

    %% I can't: there is no such thing in this home.
    no_such [dyn] : cmd(A) * $scope(yes, none) -o refused(A, no_such).
    %% That is not something I can do there.
    cannot [dyn] : cmd(A) * $scope(no, none) * $able(none, A) -o refused(A, cannot).
    %% I can't: it does not answer.
    deaf [dyn] : cmd(A) * $able(any, A) * $reach(none, A) -o refused(A, unreached).
    %% That is not a value it takes.
    unfit [dyn] : cmd(A) * $able(any, A) * $reach(any, A) * $fits(none, A) -o refused(A, unfit).
    %% It is already so.
    already [dyn] : cmd(A) * $able(any, A) * $reach(any, A) * $fits(any, A) * $settled(yes, A) -o refused(A, already).
    %% I do it.
    go [dyn] : cmd(A) * $able(any, A) * $reach(any, A) * $fits(any, A) * $settled(no, A) -o done(A).

    %% It did not get through.
    not_reached [dyn] : failed(A) -o unreached(A).

    %% Nobody has been there for a while: I turn the lights off.
    vacant_off [dyn] : occurred(vacated) * $is(any, on, light) -o auto(turn_off).
    %% Nobody has been there for a while, and no light is on.
    vacant_dark [dyn] : occurred(vacated) * $is(none, on, light) -o one.
    %% Someone is back: I turn on what I had turned off.
    welcome [dyn] : occurred(entered) * $marked(any, turn_off) -o auto(turn_on).
    %% Someone is back, and I had turned nothing off.
    entered_plain [dyn] : occurred(entered) * $marked(none, turn_off) -o one.

The six rules of a wish are exclusive and complete: every wish about every subject is answered by exactly one of
them, and the first that applies in their order is the reason she gives. "The kitchen lights on" and "the bedroom
lamp on" are the same rule, `go`.

**The deed** (`act`). A rule that fires does not name what it acts on: it is a deed on the subject, and the world
carries it out. Of the subject's devices (narrowed to a kind, or to those she marked), those that can take the act,
that answer, that the value fits and that are not so already get an order (the entity, its provider, the act, what
and the value) and their prediction, read back after the grace like any command; the others are left, each with
why (cannot, unreachable, unfit, already). The host hands each order to its provider. Which deed a rule is, is the
host's table: `go` is the wish's own act on the whole subject; `vacant_off` is `turn_off` on the subject's lights,
marking each; `welcome` is `turn_on` on those she marked, taking the mark off.

**The mark.** What she remembers about a thing ("I turned this one off") cannot be an atom of her rules, which name
no thing. It is a fact of the thing, kept in the world as her conclusion about it. A mark is one of the acts (her
own deed on the thing), so its vocabulary is closed too. `vacant_off` marks only the lights it gave an order: a
light that was off before is not turned on when someone comes back.

**The occurrence.** The world sees some things happen by itself and says so, once, with their subject:

| subject | occurrence | seen by |
|---|---|---|
| a room with a presence sensor | `vacated`, `entered` | its presence decays or rises (the world's own watch) |
| a room with a thermometer, a hygrometer | `got_cold`, `got_warm`, `got_humid` | the reading crosses the home's threshold (the world's own watch; the threshold pair its band) |
| a device | `lost`, `back` | a reading says it does not answer, or answers again |
| a device | `turned_on`, `turned_off`, `opened`, `shut`, `played`, `paused`, `stopped` | someone else's change: a reading that differs from the last, no command of hers waiting on the device (her deed's side effects are hers) |

A room's thermometer and hygrometer are the room's readings, as its presence sensor is: the provider names them, the
world reads them, and the frame says how the subject's rooms are (`climate(yes|no, cold|warm|humid)`). The host
brings each occurrence to the rules as it brings a person's words: focus on its subject, then the arrival. A package
takes the occurrences its `home_event` type lists; the others are said and kept, not dropped. `still` tells a
room's climate while the frame still has it so; `taken_back` is a deed with no act: someone turned on what she had
turned off, and her mark comes off, so she does not turn it on again when someone comes back.

**The host's part** (`sitl/homeloop/home_loop.py`; in the big SITL `sitl/loop.py`): for each matter, focus, give the
frame's lines with the arrival, run the rules, send the fired rule's deed, hand each order to its provider, and
clear the focus when no arrival of the matter waits. The value stays with the host, typed, as the payload of the
order; the world is given its text.

What changes in her rules, and what does not:

| today | becomes |
|---|---|
| `type light {l1 .. l16 lx la}` and three more pools | no type for a thing of the home; entries of the world |
| `$light_in(L, R)`, `$unit_in`, `$tv_in`, `has_unit`, `no_unit`: readings every beat | the subject's selection (a room, a kind); the frame |
| one package's rules per appliance (`light_on`, the unit's, the TV's) | six rules for any wish; a kind's own policy rules over `$is(_, _, kind)` |
| `lx`, `la`, `ux`, `ua`, `tx`, `rx` | the frame's scope `none`; "which one?" settled by interpretation |
| `#init light_swept(l1, home) 1` × 16; `auto_off(L)` | a mark of the thing, in the world |
| a scene's exception as a second light variable (`L <> E`) | the selection's `except` |
| the rule bodies (`cmd * state * $ok -o state' * done`) | the belief is the world's alone: a rule concludes its outcome, the world predicts and reads back |

**What this shape cannot say**, and what to do then:

- **A rule relates no two things.** "The light beside the television that is playing" is no rule over two devices.
  It is a question about one subject, so it needs a frame belief that answers it (as `subject_is(playing, player)`
  answers "is something playing here"), or an occurrence of the world's. Each is a small, tested addition to the
  world's closed vocabulary, not a rule over the home. This is the price of a fixed image, and the place where the
  design will be extended as her deployed packages move onto it (§10 step 6).
- **A rule does not count.** The frame says none, any, all (the package chooses its levels); "three of the five"
  is not a level. A package can add a level (`some`, `most`), never a number.
- **A mixed subject gets one answer.** "Everything on" in a room with a lamp and a door fires `go`: the lamp is
  ordered and the door is left as `cannot`. What was left is the host's to say from the deed's reply; no rule fires
  for it.
- **One matter at a time.** A second wish waits a beat while the first is answered (the big SITL queues it). An
  occurrence reaches the rules a beat after the world saw it.

## 6. The image is one

- **Nothing is built on a machine.** A discovery is an event the world folds; her image is the one that was
  certified. A phone, a Pi and a desktop run the same image, and a home of two lights and one of two hundred
  devices run the same image.
- **Identity**: `image.golden` again pins one image for every home. A home is not in the image's hash; it is in the
  world's (its entries), and so in the world's replay and snapshot.
- **Certification** is of the image against reference homes (an empty home, a flat with and without its floor, a
  house of two floors): the same cases on each (§9).
- **What a machine needs** to have a home: a provider that tells one. A machine with no provider has an empty home,
  and her rules answer for it (`no_such`).

## 7. What it costs (measured)

| | ground events |
|---|---|
| the image deployed on Pascal (§2), slot pools | 221,604 |
| its lights member alone, with two real lights | 19,867 |
| this document's first version: an instance compiled per home, the reference house of 21 devices | 458 (and a compiler on the machine) |
| **the subject model: every home** | **74** (70 before step 7's two rules of a dark mode) |

The 74 are the seventeen rules over their closed types (eight acts, ten events, three climates); they do not grow with the home. What
grows with the home is the world: one entry a thing, one variable a capability, and the frame, which is computed
over the subject's devices when a subject is named and kept current while it is: linear in the subject. A
discovered home's day replays and restores at every cut (metis-worlds `home/found_test.go`).

## 8. Enumeration elsewhere: the audit

The same cause is in other members, in three forms. Each has a known cure in the language as it is.

| form | where | the product | the cure | expected |
|---|---|---|---|---|
| **A pair of closed types with no static guard.** A rule over a deed and a class grounds for all 23 × 82 = 1,886 pairs; only 194 are pairs where the deed applies to the class. | director (the ontology's `pursuit`, `security`, `activity`): `not_on_a_guess` 33,948, `not_a_yes`, `not_an_always`, `not_a_no` 16,974 each, `declined` 11,316; `unwant` 6,724 = class 82 × class 82 | deed × class × … | the guard the `agency` rules already carry: `applying(D, K)` (a `bwd` table). For class × class: a static table of the pairs that can be (`wanted_for`'s extent). | about a tenth: 1,886 → 194 pairs |
| **A pool and its topology as readings.** | lights: the `fan_*_except_*` rules, 14,400 of 19,867; air and comfort: unit × room | light × light × room × mode | §5: no thing of the home in a rule: the subject, the exception in its selection | constant: 60 for every home |
| **Before and after in one rule.** A change from one member to another grounds the square of the type. | music `mood_switch` and glow `mood_glow_change`: 11,664 each = old mood × new mood × genre 18 × genre 18; `something_else`, `switch`, `reglow`: genre 18² | type² (× type²) | two rules through one neutral fact: end what plays, whatever it is (18), then begin what is wanted (18 × the moods that pick it) | 11,664 → a few hundred |

The rules named in this table are about 141,000 of the home image's 221,604 events. The live image (68,284) has the
same lights, glow and music members; the planner's image (`ontology/behavior/plan`, 168,298) is not broken down here. The audit
is by ground event names in each member's
`sidecar.json`; the cures are proposals, to be measured one by one, each a change to rules that goes through this
repository's loop.

**Landed (2026-12-12, subject s-41214ea0, measured with `ontology/audit.py`):** the first form (24ae83a: the
confirmation protocol, `not_on_a_guess` and `unwant` ground only over the pairs that can be) took the home image
from 220,984 ground events to 90,747 (93 to 39 MB; the director 168,128 to 37,891); the third (5b668d0: one offer
takes another's place in two halves) took the music member from 13,639 to 1,741 and the home image to 64,809
(28 MB). The second form, the pools, is §5's: her packages onto the subject (§10 step 7), not started.

The rule for new rules, from this: **every variable of a rule is tied to another by a static fact, or it is alone.**
A rule with two free variables of closed types grounds their product; `metisc --cost` and the audit script of §11
show it before it ships.

## 9. The closed loop (the first test)

**Built and run (2026-12-12): `sitl/homeloop/`, its README the report.** On the subject model, through the real
semantic world (metis-worlds 1e1720d, `sitl/semworld-step`) and one image for every home: 337 cases on the
reference house, 71 on a flat (its fan of three speeds), 70 on the same flat with one floor, 11 on an empty home,
and 260 on a running Home Assistant (2026.11.3, the fake integration, its real registries and MCP server, run
twice from different states): none wrong.

A limited SITL that closes the loop through Home Assistant's MCP server and her rules, with no model in it:

    fake Home Assistant ──registries──► discover.py (the provider's part) ──discovered──► the semantic world
          ▲                                                                                │ names, frame
          │                                                                                ▼
          └── MCP: the service on the entity ◄── the carrier (order → service) ◄── orders ◄── act ◄── her rules
          │                                                                                ▲
          └── state ───────────────────────────────────────────────────────────────────────┘ (ha_state)

- **The fake** is `sitl/homeloop/fake.py`: Home Assistant's registries, states and services in the process, for
  four reference homes (`homes/`). A running Home Assistant takes its place through `ha.py` (its websocket
  registries, its MCP server); `rig.py` starts a throwaway one, never the house's.
- **Tools, from a REPL or a script** (`home_loop.py`): `discover` (the home as the world names it), `call` (a wish
  about a device or a setting), `sweep` (a wish about a room, a floor, the home), `vacant` and `enter` (a room's
  presence), `air` (a room's thermometer and hygrometer moving), `hand` (someone's own change), `away` and
  `answers` (a device that stops answering), `find` (what words lead to), `report` (each thing's state as Home Assistant has it and as the world
  believes it).
- **Cases** (`cases.py`), written over whatever home is discovered, each with its control: every device's every
  capability once (on, off, each level, each mode, open, shut, stop, play, pause, each setting), the same wish again
  (`already`, nothing called), a value out of bounds (`unfit`), a wish the device cannot take (`cannot`); a thing
  not in the home (`no_such`); a wish about a room, a floor and the whole home (one rule, as many orders as devices
  that take it, the others left with why); a room left vacant and entered again (its lights off and marked, the
  marked ones on again, one that was off before left off); a second discovery (the same handles); and what the
  home's owner changes: a device unavailable (`deaf`), a device that takes the call and does not move (done, and the
  world's own surprise), a provider that refuses (`not_reached`), a device renamed (a new handle, the same entry and
  beliefs), a device added.
- **Naming checks**, on every discovery: unique, a device under its room, a setting under its device, the floor
  rule, no room said twice.
- **The control of the cases**: a carrier that calls the wrong service is caught (the readings are Home Assistant's,
  not the rules' belief).

**What the running Home Assistant showed** that the fake in the process had hidden. On the first version: a cover
that cannot stop midway, a value clamped and not refused, a room said twice in a device's name. On this one: a fan
of two speeds asked 51 % went to a speed of its own, and the world, which had predicted 51, was surprised by a
device that had obeyed (5 of 253 cases wrong on the first run). The cure is in the model, not in the case: a
provider says the values such a level takes, and the world orders, predicts and reads back the nearest
(metis-worlds 3186641). The fake has a fan of three speeds now, so the case runs in the process too.

### In the big SITL (built and run, 2026-12-12)

The same package runs under this repository's own loop (`sitl/loop.py`: metis-agent's `Live` on a linked image, the
semantic world, the world contracts, the adapters, `sitl/regress.py`'s baseline), as the composition
`workspaces/named`: one member, `home`, under a director of its own. Its image is the same for every home; the
reference house arrives in a scenario's first event.

- **The world's genesis has no home in it** (`world/home.map.json`: no room, no light). A scenario's `discovered`
  event brings the house from `world/house.discovered.json`, which is what `discover.py` finds in the reference
  house (a test keeps the copy fresh).
- **A matter carries its subject.** A scenario's `say` event has a `subject` (`{device: "kitchen ceiling light"}`,
  `{room: kitchen, kind: light}`) and an atom with no device in it (`cmd(turn_on)`). The loop names the subject to
  the world before the beat's settle and gives the frame's lines with the beat's; one matter at a time, a second
  one waits a beat. What the world sees happen comes back the same way, a beat later.
- **One contract**, `workspaces/named/world/contracts/home.yaml`: no command names a device. A fired rule is a deed
  (`go`; `vacant_off`: off, the lights, marked; `welcome`: on, the marked, unmarked; `taken_back`: no act, the mark
  off); the loop sends it to the world
  and carries each order as Home Assistant's own `homeassistant__call_action {action: "<domain>.turn_on", target:
  {entity_id}}`. A scenario's essence in the baseline records which devices each deed ordered and which it left.
- **Six scenarios**, in the baseline: a light on by the words it is called by, on again (`already`, nothing is
  called) and off; a light that takes the call and does not move (the world, which predicted it on, raises its own
  surprise after 15 s, at the same beat as before); a name the home lacks, a door that cannot be turned on, and a
  room's lights as one subject (two orders from the one rule); a kitchen left vacant (its light that was on goes
  off and is marked, the living room's stays on) and entered again (the marked light on again, the counter light,
  off before, left off); the same kitchen whose light someone turns on themselves before coming back (`turned_on`
  about the light, her mark taken off; on `entered` nothing is turned on); the hall's own thermometer cooling past
  the home's threshold (`got_cold` once, told by `still`; warmed again, nothing more).
- **What it does not show.** The device simulator of this loop carries on and off only; the other acts are the closed
  loop's. Which subject a person's words mean is interpretation's: the scenarios give the selection. Her
  ontology's gate is off in these scenarios.

## 10. Steps

1. **This document.**
2. **The world**: the discovered home, the subject, the frame, the deed, the mark, the occurrence (metis-worlds
   `libs/semantic-world/go`, 1e1720d; its tests replay and restore a discovered home at every cut). A room's
   climate and the occurrences besides presence (§5) since 1e1720d. **Built.**
3. **The closed loop** (§9), `sitl/homeloop/`: the one package, the provider's part, the cases on four reference
   homes and on a running Home Assistant. **Built.**
4. **The big SITL** (§9): `workspaces/named` on the fixed image, the loop's subject, deed and occurrence, six
   scenarios in the baseline, its image certified. **Built.**
5. **Her running host** (metis-runtime `pkg/metishome/subject.go`, 1dda49b; nina-live branch
   `subject/running-host`). A package with a `subject.yaml` beside its program (`sitl/homeloop/`: the deeds, the
   arrivals, the occurrences it takes, its outcomes) is served by the subject host. A call's target is a selection,
   its value the payload (`intent.yaml`: every slot rides; no atom carries a device): the host takes the command
   before the tick and names its subject to the world, so the frame and `cmd(A)` reach the rules in one beat, one
   matter at a time. A fired deed's orders go to each device's provider (the embedding's carrier: her providers'
   `nina_home_do`); what the deed left and what was not reached are said with the call's outcome; a deed none of
   whose orders was carried fails the call. What the world sees happen comes to the rules the same way. In nina-live
   the providers' device lists are told to the world as their `discovered` events (a bridge until step 6), and her
   log hands each settle's occurrences in. Tested in metis-runtime on a discovered home (the host as the world's
   writer, and under an embedding's log). **Built; off:** no composition of hers has a subject package (step 7).
6. **The providers** (branches `world/discovered` of nina-ha-plugin, nina-tuya-plugin and nina-prana-plugin;
   nina-live `subject/rediscover`; with claudia to merge). `nina_home_discover` tells the home as the `discovered`
   event takes it (`home`, and what her model has no kind for), beside the slot model's map until step 7.
   - Home Assistant: `discover/home.go`, a port of `sitl/homeloop/discover.py` held equal to it on the two
     reference houses.
   - Tuya: rooms by the person's names, with their thermometers.
   - Prana: each unit a fan in the person's room, its preset a mode, heater and winter its settings.

   `nina_home_do` takes an order of the world's (act on entity; set: what, value), carried by the entity's own
   service and checked against its own bounds. The home is discovered again (the maintainer, 2026-12-12): at the
   person's word (her tool `home_find`, which says what is new, gone and renamed), when Home Assistant is back after
   a loss (the plugin asks, `home_rediscover`), and when a provider's process starts anew. Rooms across providers
   stay the person's to keep apart. **Built; off** until step 7 serves a subject package.
7. **Her packages onto the subject** (lights, air, comfort, scenes, the fans of a scene's wish), one by one through
   this repository's loop (`sitl/regress.py`, the real-Nina SITL); each policy that relates two things becomes a
   frame belief or an occurrence (§5). The slot pools and the wildcards are retired. HomeBench's targeted subsets
   (`mine.py --vs`), then the deployment.

   **Found (2026-12-12):** the runtime needs nothing more. A subject package works as a member of her composition:
   the director forwards the person's call and the host takes it before the member's tick (metis-runtime
   `subject_composed_test.go`).

   **The first slice, built 2026-12-12 (branches, not deployed): the lights and the scenes' light sweep.**
   - **Her member `devices`** (nina-narratives `devices/devices`, her own files: it names no entity or service and
     serves every provider; `home` clashed with the scene constant) replaces the lights card (retired from
     nina-ha-plugin; a frozen copy for the ontology's tests in `ontology/testdata/lights`). Its tool is
     `home_devices`; its rules are the loop's (§9) and two of a dark mode: 74 ground events.
   - **A scene's lights through the world.** NIGHT and AWAY are an occurrence on the home, less the call's
     exception (metis-runtime 53b18bb, `subject_scenes_test.go`): her member turns the lights off (`mode_off`), or
     says that none was on (`mode_dark`, told: the person set it). `scene_light_scope` and the room and light pools
     of the scenes are gone. Her gate checks the exception against the home the world found (metis-worlds
     `Home.Called`, 4dcdfa2) and asks "which room or light?" when it names nothing here or two things; it is passed
     on in the person's words.
   - **The answers (a) and (b)** (the maintainer, 2026-12-12): entering a room turns back on what she turned off
     (`welcome`, in place of the offer `welcome_dark`); the device packages built on Home Assistant's entity schema
     stay in nina-ha-plugin, and the member `devices`, which nothing there is, lives here.
   - **The presence carrier** for the ontology moved from the lights to the comfort (`present`, `presence`).
   - **Her bridge:** ON and OFF are the lighting's, as the lights card's were; its other verbs (SET, STOP, OPEN,
     SHUT, PLAY, PAUSE) reach any kind and are not hers (`hers: false`), or every idea of hers on a function was
     ambiguous between her member and the card of its kind (nina-live's core tests found it with the air's advice).
   - **Found on the way:** a deed no provider took said "I do it" and told the rules' "done" (metis-runtime 8d3f18b);
     "all but the kitchen" left nothing out, because the kitchen's only switch answers to the room's name (metis-
     worlds 4dcdfa2); her gate rewrote an exception to a slot id the world does not know, so every light went off.

   **Changed behaviour, for the maintainer:**
   - A light turned on in a room already empty is no longer turned off: `vacant_off` waits for the world's
     `vacated`, the crossing to empty (SITL `smh-rooms`: `required-vacant_off`). The lights card fired on the pool's
     state.
   - "Turn off the light", no room, with lights in two rooms: the card asked which room; her member reads a kind
     with no room as the home's of that kind (`selection`), and a device word only as a device's name.

   **Still in the slot model:** air, comfort, the TV, the capacity's light and room pools (`home_world.llp`), which
   her other members still read.
8. **The audit's cures** (§8), one by one, each measured.

`ha_device` (nina-ha-plugin `ha/device-tool`) is retired by step 7: a tool that reaches Home Assistant by its own
names beside her rules is the wrong shape. Its checks (a refused service is no done; a kind by Home Assistant's own
model) are the world's and the carrier's now.

## 11. How the numbers were taken

- The deployed image: for each member, `grep -c '^E' members/<m>/ground.wire`; the rules and their variables from the
  event names in `members/<m>/sidecar.json` (`rule[X=c,…]`).
- The applying pairs: `ontology/providers.py`'s `ontology()` and `applies()` over every deed and class: 194 of 1,886.
- The subject model's image: `metisc --wire sitl/homeloop/home_devices.llp`, the count of `E` lines: 74
  (metis-lang as pinned by `.github/workflows/catalog.yml`); a test asserts it.
- The compiled instance (this document's first version, removed): the reference house's generated `home.llp`, the
  same count: 458.
- The cases: `python3 sitl/homeloop/cases.py --fake sitl/homeloop/homes/<home>.yaml` (`--all` lists them);
  `sitl/homeloop/test_homeloop.py` runs them on the four homes.

## 12. Open, for the maintainer

1. **Her deployed packages** (step 7) are the large part that remains, and the one that changes what Nina does at
   home. Suggested: after the host (step 5) carries one wish end to end on Pascal's own plugin devices, move the
   lights package first, behind the real-Nina SITL.
2. **One subject at a time.** Simple, and enough for a wish and for a room's presence. Two matters in one beat
   queue. Suggested: keep it until a real case needs two.
3. **Who resolves words.** The world knows what each thing is called by and resolves a selection given as words;
   the model could instead be given the handles and choose. Suggested: both, as now: the model is given handles and
   words, sends either, and words that fit several things are no subject, so she asks.
4. **A rename renames** (§4.5). The alternative is a handle fixed at first discovery, which drifts from what the
   person calls it. Suggested: rename, the entry kept by its provider's id.
5. **Kinds stay Home Assistant's** (§3): a purifier is a fan. Suggested: yes; a household that needs finer kinds
   labels them in Home Assistant, and labels can become selections later.
