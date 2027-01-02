# ontology3: one vocabulary, in groups of modules by domain (experimental)

The maintainer, 2026-12-13: one united vocabulary across the standard ontologies, without bridges and without
provenance ("we will never keep them backward compatible and consistent"), split into modules by domain, with
contradictions verified on the one tree and its relations.

A term is a plain name (`person`, `sensor_point`, `temperature`, `deg_c_unit`), declared once, in the module of its
domain; one tree of classes under one top; no contradiction allowed. 12,088 terms (5,057 classes, 2,541 properties,
4,456 values, 34 datatypes) and 78,810 statements, in 18 modules, kept by hand. It was written from 19 published
vocabularies (`NOTICE.md` names them, as their licences ask) and from the classes of her own ontology
(`../ontology/classes`), and keeps no record of which term came from where. No image includes it yet, and no rule
of hers reads it yet: "Her own classes" below says where that stands.

## The groups

The modules stand in groups, and the groups are layers (the file `layers`, lowest first): a statement names no term
of a group above its module's, so a group stands with only those below it: it compiles, has a whole tree under
`thing`, and no flaw. A higher group may say more of a lower term (`policy/privacy` says an organization is a legal
entity); a lower one never knows.

| group | module | holds |
|---|---|---|
| | `logic` | the relations, the rules that say what follows, the flaws (written by hand; no term) |
| `base`: what everything is said with | `core` | the top of the tree, collections, enumerations and structured values with no domain of their own, datatypes |
| | `time` | instants, intervals, durations, calendars |
| | `quantities` | kinds of quantity, units, prefixes, systems of units, dimensions |
| | `observation` | sensors and actuators, observations, samples, what is observed and what it is observed of |
| | `places` | sites, buildings, storeys, rooms, zones, regions, geometry |
| | `navigation` | the ways between places: points, directed passages, links between storeys, landmarks, exits |
| | `agents` | people, groups, organizations, roles, membership, contact details |
| | `actions` | what is done and what happens, who did what |
| | `records` | documents, datasets, catalogs, creative works, media |
| `domains`: the fields of life | `devices` | equipment, systems, data points, functions, commands, states |
| | `food` | recipes, menus, nutrition, places to eat |
| | `health` | schema.org's medical and biochemical branch |
| | `travel` | trips, reservations, tickets, lodging, vehicles |
| | `commerce` | products, offers, orders, deliveries, payments |
| | `communication` | messages, notes, threads, annotations |
| | `home` | life in a home or an office: what the place does for those in it, what goes on there, what it uses up, what may go wrong |
| `policy`: what may be known and done | `privacy` | purposes, legal bases, data categories, consent, measures, risk |
| | `rights` | policies, permissions, prohibitions, duties, constraints |

Her own reasoning units (`../ontology`) belong above these: `security` and `evidence` (which source is believed)
with `policy`, and a group `behavior` on top: `qualities`, `activity`, `influence`, `remedy`, `agency`, `pursuit`,
`attention`, `meaning`. They read this tree already ("Cuts" below) but stand where they stood: two hosts find
them by their path, so moving them is a change to those hosts first.

## Her own classes

The classes of her own ontology (`../ontology/classes/facts.llp`: 82, with what is under what and what is never the
same thing) stand in this tree, in the modules of their domains, each with the note she wrote of it. Every one of
her 159 statements still follows here, and no flaw arose. Her rules read the tree from here ("Cuts" below).

- 19 were here already under her name or another: `thing`, `agent`, `person`, `group`, `place`, `occurrence`,
  `device`, `window`, `door`, `plan`, `statement`, `document`, `recipe`, `order`, `ticket`, and three whose standard
  name gave way to hers: `cooking` (was `cook_action`), `journey` (`travel_action`), `delivery` (`delivery_event`).
  Her `service` is `service_agent` here (the one who provides; `service` is what is provided).
- 59 are new: what people do (`activity`, `procedure`, `gathering`, `rest`, `sleep`, `play`, `work`, …), what works
  by itself (`function`: `heating`, `airing`, `lighting`, `timer`, `scene`, `mood`, `climate`), what happens by
  itself (`phenomenon`: `weather`, `hazard`, `departure`, `disruption`), and things (`record`, `supply`, `opening`,
  `lock`, `parcel`, …).
- Where a standard term had her name and another meaning, the standard term took a qualifying word: `lighting`
  (light fixtures) is `light_fixture`; `function` and `task` (what a device is for) are `device_function`,
  `device_task`; `activity` and `work` (quantities) are `activity_quantity`, `work_quantity`; `play` (for the
  stage) is `theatre_play`; `frost` (the substance) is `frost_substance`; `procedure` (a method of observing) is
  `procedure_specification`; the properties `record`, `supply`, `tool` are `has_record`, `has_supply`, `has_tool`.
- Two of hers gave way, where the plain word is the standard meaning: her `gas` (a detector's alarm) is
  `gas_hazard`, since `gas` is the substance; her `collection` (a folder, a notebook) is `document_collection`, a
  `collection` of documents.
- Her `object` (anything that is no agent, place or occurrence) is not a class here: what stood under it stands
  under `physical_object` (a device, a lock, a supply) or under `information` (her `record`). Her three nameless
  classes (`unnamed_a` …) are not vocabulary: the cut gives them, as free names.
- One contradiction, settled her way: the standards had `order` and `ticket` as `intangible`, she has them as
  records, and nothing is both. They are records.
- Stated to tie hers to the standard tree: an `activity` is an `action`, a `record` is `information`; an `arrival`
  is an `arrive_action`, `play` a `play_action`, `music` a `listen_action`, an `entry` a `list_item`, a `feed` a
  `data_feed`; `watch_action` and `view_action` are `viewing`; an airport, a station, a bus stop are a `stop`.
  Whether `activity` and `action`, or `record` and `information`, are one class each is left open.

## The tree and the names

Seven upper classes stand under `thing`, and every pair of them is disjoint:

| class | what it is |
|---|---|
| `agent` | who can act and answer for it: a person, a group, an organization, software |
| `place` | where things are: a site, a building, a room, a region |
| `physical_object` | what is there and can be touched: a device, a product, a part of a building |
| `occurrence` | what happens or is done, in time: an action, an event, an observation |
| `temporal_entity` | time itself: an instant, an interval |
| `information` | what is recorded or said about things: a document, a dataset, a message, an address, a data point |
| `intangible` | what exists by convention or description: a role, a service, a rule, a purpose, a status, a quality |

Beside them stand aspects, which a thing of any upper class can also be, and which are disjoint with nothing by
themselves: `feature_of_interest`, `measurable`, `collection`, `entity`, `object`, `influence`, `result`,
`platform`, `web_thing`, and schema.org's `medical_entity`, `bio_chem_entity`, `taxon`.

A business or an institution is an organization: it is at a place, it is not one (`restaurant`, `hospital`,
`school` are agents; `hospital_building`, `school_building`, `library_room` are places).

Names are snake case, and a name is of one type only:

- a kind of action is `<verb>_action` (`play_action`, `store_action`, `delete_action`);
- a data point of a device is `…_point` (`temperature_sensor_point`; a `setpoint` keeps its name), and `sensor` is
  the device;
- a kind of quantity is a class (`temperature`, with `dry_bulb_temperature` under it); a unit is a value named
  `…_unit` (`deg_c_unit`, `kilo_w_hr_unit`); a tag is `…_tag`;
- a property that would share its name with a class is `has_<name>` (`has_duration`, `has_unit`);
- where one word has two meanings, each has its own name (`duration` a length of time, `duration_bound` how long
  processing may last, `iso_duration` the datatype).

A property's `domain` (and `range`) is what whatever has it must be; `domain_union` gives alternatives;
`domain_includes` says only what it is meant for. A property that several vocabularies had is whatever any of them
was, so where they disagreed its domain is the weaker form.

## The format, and the abstract types

A module is `<group>/<module>/<module>.llp` (its header: what it holds, `% needs:`), `facts.llp` beside it (its
terms, one after another: the declaration, then what is stated of the term or, of a lower group's term, with it)
and `sim/` (the module alone, to load).

The logic member declares four types and completes none (`types (class property value datatype).`): its relations
and rules are about a class, a property, a value, a datatype, whatever those are. The modules do the same. A type's
members are given by an **instance**, a file that completes the types for one use:

| instance | completes the types with |
|---|---|
| `terms.llp` (with `world.llp`) | every term of every module |
| `<group>/terms.llp` (with `<group>/world.llp`) | the terms of the group and of those below it |
| `<group>/<module>/sim/terms.llp` (with `sim/named.llp`, `sim/world.llp`) | the module's own terms and those of other modules that it names (`named.llp` declares the others') |
| `fixture/terms.llp` | a few invented terms, for the rules' own test |

So the same rules read the whole vocabulary, one module, or a small image that takes only the classes it needs:
nothing in a rule names a term. `tools/terms.py` derives the first three from the declarations (Metis lets
`type class {…}` stand once in a unit, and the modules are many); it refuses a term declared twice, a statement that
names an undeclared term or one of another type, a statement that names a term of a higher group, and a `% needs:`
that is not what the module names.

What the types settle: a name is of one type. What one vocabulary called a class and
another an individual is a class; a property never shares a name with a class (`has_<name>`); a statement about a
class itself (`kind_holds(applicable_unit, temperature, deg_c_unit)`) is told apart from one about its instances
(`holds`).

## The check

    METISC=… METISPY=… ontology/vocabulary.py [--flaws]

1. declarations and layers (above): each group's classes, with those below, all stand under `thing`; the
   instances are current;
2. the logic alone is abstract and nothing else; the fixture, each module alone, each group with those below and
   all together compile, and `metisc --lint --strict` finds nothing in them; the compiler refuses a statement naming
   a term its instance does not hold;
3. the rules read alike: on `fixture/`, metispy's tabled SLD solver, metisc's grounding and the least model
   (`model.py`) give every derived relation the same members, and every flaw fires;
4. no flaw in any module alone, in any group with those below, nor in all together (the least model). Nothing is accepted: a flaw fails the
   check. And the check can see: one wrong statement added to a real module raises its flaw;
5. the cuts: each is current, compiles with no lint finding and no flaw, and says among its classes what the whole
   says;
6. size.

The flaws: a circle of classes, a class under two disjoint ones, a value of two disjoint classes, a property of
both sorts or with a class and a datatype for range, a property whose domains (or ranges) are disjoint, a class
that itself stands where a property's domain or range asks a class disjoint with it, and the asymmetric,
irreflexive and disjoint properties. The domain and range flaws are how two properties of different meaning under
one name show.

## What the check does not say

No flaw means the stated disjointness, domains, ranges and sorts do not contradict each other. It does not mean
every merge by name is right: two classes of one name whose vocabularies state nothing that disagrees are one
class here (the names shared across vocabularies were read by hand when it was written). And where the
vocabularies state little disjointness (schema.org, SAREF, SOSA, DPV state almost none), the seven upper classes
carry it.

## What it costs compiled

Measured 2026-12-13 with metisc (`--link`, and `metisc build` on a copy of `workspaces/named` with the whole
vocabulary included in its member) and metis-lang's C++ runtime on x86-64 (peak memory once the ground program is
loaded; an empty program takes 3.6 MB).

The vocabulary itself costs a device nothing. Its statements and horn rules are answered when the image is built:
an image holds only the ground instances of the rules that act, and a statement no such rule reads leaves nothing
behind. The whole of ontology3 linked alone is a 91-byte program; the `named` composition with all of it included
is byte for byte the image it was without (8,250 bytes, 74 ground rules).

What costs is each rule that reads it, once per binding its premises admit: about 85 to 140 bytes of image and
0.45 to 0.65 kB of memory for each ground rule.

| a rule of her own that reads | ground rules | image | memory over empty |
|---|---:|---:|---:|
| the kinds of device (`above(C, device)`) | 320 | 0.03 MB | 0.3 MB |
| every unit (`member(unit, V)`) | 2,896 | 0.26 MB | 2.0 MB |
| any class (a variable of type `class`, nothing narrowing it) | 4,962 | 0.49 MB | 3.3 MB |
| a class and each class above it (`above(C, D)`) | 32,828 | 3.6 MB | 14 MB |
| a class and each property it may have (`above(C, D) * domain(P, D)`) | 35,769 | 4.3 MB | 23 MB |
| any class with any datatype (two variables, nothing narrowing them) | 168,708 | 23 MB | 107 MB |

For scale, the home's director today is 208,080 ground rules, 40 MB of image and 100 MB of memory.

So for a small device: a rule's variable of one of the four types ranges over every term of that type the member's
instance holds, unless a statement in its premises narrows it. Narrow by the tree (`above(C, device)`), or give
the member only the modules it needs (`time` alone holds 25 classes: the same rule is 25 ground rules). Two
unnarrowed variables multiply.

Building is the build machine's cost, not the device's: metisc takes 245 MB and 3 s to link the whole vocabulary
(700 MB for the largest row above), and `metisc build` of a composition that includes it took 160 s where the
composition without it takes a moment. Not measured: her Go runtime, a 32-bit device, and the sidecar (the
sentences, 1.3 to 1.7 times the image on disk), which a host may or may not load.

## Cuts: what an image compiles

An image cannot compile the whole vocabulary (the table above), and it need not: her rules name a few classes. A
**cut** is that list, written by hand (`cuts/<name>/cut`); `tools/cut.py` derives from the whole vocabulary:

| file | holds |
|---|---|
| `cuts/<name>/terms.llp` | the instance: the cut's classes, and no property, value or datatype |
| `cuts/<name>/facts.llp` | what the whole says among them: the nearest of them above each, and which are never the same thing |
| `cuts/<name>/world.llp` | the cut with the logic member, to load |
| `cuts/<name>/above.tsv` | every other class, and the nearest classes of the cut above it |

In a composition a type gets its members in one place, the capacity's instance, and the same abstract type is the
same in every member (metis-lang spec 15, I6): so a composition has one cut, and it is what its capacity includes.
`above.tsv` is for her semantic world: a thing of any class of the vocabulary (a plugin's, a provider's) is judged
as the classes of the cut above it, so no machine needs a compiler for a class it has not met.

`cuts/nina` is hers: her own 78 classes and the two upper classes that stand where her `object` stood
(`physical_object`, `information`), 80, and three free names (`unnamed_a` …: a closed type cannot take a new name,
so it holds a few for what a person names that no class covers). The check holds it to the whole: among those 80 it
says exactly what the whole says of "under" (313 pairs) and of "never both" (2,689 pairs). Against her own tree as
she wrote it, "under" is the same pair for pair (286 among her 78), and "never both" holds everything she stated
and 79 pairs more: a record is no device, door, lock, opening, tool or window (the whole knows it; her tree only
knew both were objects). The other upper classes are left out on purpose: every class more costs her image about
two in a hundred ground rules, and no rule of hers speaks of an intangible.

**Her rules read this cut.** The list says `@tree ../../../ontology/classes/facts.llp`: `tools/cut.py` writes the cut
once more in the form her tree unit reads (`type class`, one `is_a` each, `disjoint`), and that file, once written
by hand, is now derived: a class of hers is added or changed here, in the vocabulary and in the list, never there.
The form is kept because two hosts read that file line by line (metis-runtime's ontolink, nina-live's loop), and
her units by their directory under `../ontology`: so her units have not moved into the groups above, and their
relations keep their names (`is_a`, `within`, `never`). With the cut her whole ontology is 211,833 ground rules
(207,586 before: one class more).

**What only some images have.** A class the list says under `@ported` is in the tree every image reads, and is dropped
where no port reaches it; the director's sidecar then lists it as dropped, so a new one moves every image. A class
under `@beside PATH TYPE` is written in a file of its own instead (the car's: `../ontology/classes/car.llp`, `type
car_system < class {…}`), which only the compositions that include it have, and no other image moves. A plugin's port
includes it with the rest (`../ontology/port/terms.llp`). No class of the tree may stand under one of these: the tool
refuses it.

**What the table says** (`above.tsv`: a class, the nearest classes of the cut above it, the classes of the cut it
serves). 4,941 other classes reduce to the cut, most to an upper class (1,135 to `information`, 319 to `device`,
296 to `occurrence`, 245 to `agent`, 210 to `place`; 2,658 only to `thing`: what is intangible, substances,
systems, anatomy).

**What a kind of device serves.** A luminaire is under `device`, not under her `lighting`: `lighting` is what goes
on, a luminaire is a thing. What a kind serves is a relation between classes, not a place in the tree: the property
`serves` (`domains/home`), stated of kinds (`kinds_hold(serves, light_fixture, lighting).`) and holding of every
kind below (a luminaire, a ceiling fan under `fan`). Eleven statements today: light fixtures and lamps serve
lighting; fans and air handling units airing; space and unit heaters, radiators and boilers heating; a wall air
conditioner cooling; shading equipment shading; audio-visual equipment play. 46 classes serve a class of her cut by
them. A thermostat serves none: her `climate` is a goal for a place's air, not a device's function.

**Judged as.** A class her rules do not compile is judged as one class they do: what it serves, else the nearest
class above it (`tools/cut.py`, `judged`). A deed on a luminaire is that deed on lighting; a bus stop is a stop; a
thermostat is a device, and a device as such takes no deed. Every one of the 4,941 is judged as exactly one class
today; a class with two would have to be told apart by whoever names it. The table is written a second time beside
her tree (`../ontology/classes/above.tsv`), where the adapters' checker (`../ontology/providers.py`) and her host
(nina-live `core/judged.go`) read it: a plugin may name any class of this vocabulary, and her rules are asked with
the class of hers it is judged as.

## Keeping it

Change a module's `facts.llp` by hand: a term is its declaration (`class(X).`, `property(X).`, `value(X).`,
`datatype(X).`) followed by what is stated of it, in the module of its domain. For a change that touches many
places (a term renamed or moved, a batch of statements to place by the layers), `tools/edit.py apply FILE` does it
in the files' own form. Then:

    ontology/tools/terms.py                       # derive the instances; refuses what is declared twice or not at all
    ontology/tools/cut.py                         # derive the cuts
    METISC=… METISPY=… ontology/vocabulary.py          # must end "CONSISTENT"

`logic/logic.llp` holds every relation and rule; `model.py` reads it as written and holds no rule of its own.

