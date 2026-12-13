# ontology3, step 1: the plan applied to ontology2

Written by `tools/plan.py --write`. Nothing is merged yet: this says what the decisions in `names.yaml`, `upper.yaml` and `modules.yaml` would give.

## Size

- terms of ontology2 that are kept: 12439 (of 15501); left out: 331 deprecated, 2680 of vocabularies not encoded, 17 by decision
- united names: 11974: 4960 classes, 2524 properties, 4456 values, 34 datatypes
- names that several vocabularies share, now one term: 228
- properties renamed `has_<name>` because a class, a value or a datatype has the name: 151

## Decisions that do not fit ontology2

None.

## Naming conventions

- `as_activity` → `…_action`: 29 terms. Activity Streams' Delete, Move, Offer: kinds of action
- `dpv_processing` → `…_action`: 55 terms. DPV's Store, Use, Transfer: kinds of action on data
- `odrl_action` → `…_action`: 72 terms. ODRL's play, use: kinds of action; classes, as DPV's and AS2's of the same names are
- `brick_point` → `…_point`: 891 terms. Brick's points: a sensor point, a command point, an alarm point; a setpoint keeps its name
- `qudt_quantity_kind` → `…`: 1240 terms. QUDT's quantity kinds (Temperature, Power): classes under quantity_kind
- `brick_quantity` → `…`: 45 terms. Brick's quantities, each a narrower kind of one of QUDT's
- `unit_…` → `…_unit`: 2945 terms. QUDT's units (M, DEG_C, KiloW-HR)
- `odrl_left_operand` → `…_operand`: 34 terms. what a constraint compares: not the event or the language itself
- `td_operation_type` → `…_operation`: 18 terms. WoT's form operations (readproperty, cancelaction)
- `tag_…` → `…_tag`: 537 terms. Brick's tags (Air, Temperature, Sensor): marks a class carries, not the things themselves
- `vcard_related_type` → `…_relation`: 20 terms. parent, child, date, agent: how one person is related to another
- `vcard_telephone_type` → `…_telephone`: 7 terms. text, video, voice, cell: kinds of telephone number

## Names that are still two kinds of thing: 0


## The tree

- classes with no parent, besides `thing`: 0
- classes in a circle: 0

### The upper classes

| class | under | below it | what it is |
|---|---|---:|---|
| `thing` |  | 4961 | anything |
| `agent` | thing | 249 | who can act and answer for it: a person, a group, an organization, software |
| `place` | thing | 217 | where things are: a site, a building, a room, a region |
| `physical_object` | thing | 380 | what is there and can be touched: a device, a product, a part of a building, a substance |
| `occurrence` | thing | 301 | what happens or is done, in time: an action, an event, an observation |
| `temporal_entity` | thing | 4 | time itself: an instant, an interval |
| `information` | thing | 1149 | what is recorded or said about things: a document, a dataset, a message, an address, a data point |
| `intangible` | thing | 2411 | what exists by convention or description: a role, a service, a rule, a purpose, a status, a quality, a value |
| `feature_of_interest` | thing | 415 | aspect: whatever is observed or acted on |
| `measurable` | thing | 1353 | aspect: whatever has a measure (a quantity, a substance) |
| `collection` | thing | 75 | aspect: whatever has members (a system of devices, a campus, a list) |
| `entity` | thing | 78 | aspect: PROV's entity, whatever has a fixed form and is no activity |
| `object` | thing | 823 | aspect: Activity Streams' object, whatever a stream speaks of that is no link |
| `influence` | thing | 16 | aspect: a relation between things told as a thing of its own (PROV's qualified relations) |
| `result` | thing | 1 | aspect: whatever came out of an observation, an actuation or a sampling |
| `platform` | thing | 0 | aspect: whatever carries sensors and actuators |
| `medical_entity` | thing | 68 | aspect: schema.org's medical branch (conditions, procedures, anatomy, drugs) |
| `bio_chem_entity` | thing | 4 | aspect: schema.org's biochemical branch |
| `taxon` | thing | 0 | aspect: a group of organisms |
| `web_thing` | thing | 0 | aspect: whatever a WoT description describes, physical or virtual |

### Classes under two upper classes

Every pair of upper classes, and the classes that stand under both. A pair with none can be stated disjoint as the tree stands; a pair with some needs a decision first.

| pair | under both | stated disjoint | for example |
|---|---:|---|---|
| agent, place | 0 | yes |  |
| agent, physical_object | 0 | yes |  |
| agent, occurrence | 0 | yes |  |
| agent, temporal_entity | 0 | yes |  |
| agent, information | 0 | yes |  |
| agent, intangible | 0 | yes |  |
| place, physical_object | 0 | yes |  |
| place, occurrence | 0 | yes |  |
| place, temporal_entity | 0 | yes |  |
| place, information | 0 | yes |  |
| place, intangible | 0 | yes |  |
| physical_object, occurrence | 0 | yes |  |
| physical_object, temporal_entity | 0 | yes |  |
| physical_object, information | 0 | yes |  |
| physical_object, intangible | 0 | yes |  |
| occurrence, temporal_entity | 0 | yes |  |
| occurrence, information | 0 | yes |  |
| occurrence, intangible | 0 | yes |  |
| temporal_entity, information | 0 | yes |  |
| temporal_entity, intangible | 0 | yes |  |
| information, intangible | 0 | yes |  |

### Disjointness stated in `upper.yaml`: 21 pairs; classes they make impossible: 0


## Modules

| module | classes | properties | values | what it holds |
|---|---:|---:|---:|---|
| `health` | 104 | 151 | 120 | schema.org's medical and biochemical branch |
| `food` | 21 | 31 | 11 | recipes, menus, nutrition, places to eat |
| `travel` | 38 | 106 | 0 | trips, reservations, tickets, lodging |
| `commerce` | 152 | 199 | 0 | products, offers, orders, deliveries, payments |
| `privacy` | 846 | 120 | 0 | purposes, processing, legal bases, data categories, consent, measures, risk |
| `rights` | 30 | 38 | 40 | policies, permissions, prohibitions, duties, constraints |
| `communication` | 44 | 53 | 13 | messages, notes, threads, annotations |
| `quantities` | 1349 | 145 | 3213 | kinds of quantity, units, prefixes, systems of units, dimensions |
| `sensing` | 114 | 46 | 1 | observations, actuations, measured properties, quantities, substances |
| `devices` | 1203 | 150 | 555 | equipment, systems, sensors, actuators, data points, functions, commands, states |
| `places` | 276 | 131 | 0 | sites, buildings, storeys, rooms, zones, regions, geometry |
| `time` | 20 | 65 | 15 | instants, intervals, durations, calendars |
| `agents` | 123 | 247 | 5 | people, groups, organizations, roles, membership, contact details |
| `actions` | 282 | 124 | 0 | what is done and what happens, who did what |
| `records` | 208 | 446 | 53 | documents, datasets, catalogs, creative works, media |
| `core` | 152 | 472 | 430 | the top of the tree, collections, enumerations and structured values with no domain of their own, datatypes |

- classes with no module: 0
- classes whose nearest module roots disagree (the first in the list above takes them): 11
  - communication + actions: 3 (confirm_action, inform_action, rsvp_action)
  - commerce + sensing: 2 (dietary_supplement, drug)
  - commerce + core: 1 (product_collection)
  - commerce + actions: 1 (sell_action)
  - health + commerce: 1 (dentist)
  - privacy + agents: 1 (legal_agent)
  - travel + commerce: 1 (ski_resort)
  - health + agents: 1 (hospital)
- properties used on classes of several modules (in the module of the nearest class above them all): 238
- properties that name no class they apply to (placed by their vocabulary's subject): 573
