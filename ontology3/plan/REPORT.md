# ontology3, step 1: the plan applied to ontology2

Written by `tools/plan.py --write`. Nothing is merged yet: this says what the decisions in `names.yaml`, `upper.yaml` and `modules.yaml` would give.

## Size

- terms of ontology2 that are kept: 7719 (of 9199); left out: 331 deprecated, 1105 of vocabularies not encoded, 9 by decision
- united names: 7390: 3759 classes, 2357 properties, 1243 values, 31 datatypes
- names that several vocabularies share, now one term: 229
- properties renamed `has_<name>` because a class, a value or a datatype has the name: 133

## Decisions that do not fit ontology2

None.

## Naming conventions

- `as_activity` → `…_action`: 29 terms. Activity Streams' Delete, Move, Offer: kinds of action
- `dpv_processing` → `…_action`: 55 terms. DPV's Store, Use, Transfer: kinds of action on data
- `odrl_action` → `…_action`: 72 terms. ODRL's play, use: kinds of action; classes, as DPV's and AS2's of the same names are
- `brick_point` → `…_point`: 891 terms. Brick's points: a sensor point, a command point, an alarm point; a setpoint keeps its name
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
| `thing` |  | 3760 | anything |
| `agent` | thing | 249 | who can act and answer for it: a person, a group, an organization, software |
| `place` | thing | 217 | where things are: a site, a building, a room, a region |
| `physical_object` | thing | 404 | what is there and can be touched: a device, a product, a part of a building, a substance |
| `occurrence` | thing | 301 | what happens or is done, in time: an action, an event, an observation |
| `temporal_entity` | thing | 4 | time itself: an instant, an interval |
| `information` | thing | 1220 | what is recorded or said about things: a document, a dataset, a message, an address, a data point |
| `intangible` | thing | 1115 | what exists by convention or description: a role, a service, a rule, a purpose, a status, a quality, a value |
| `feature_of_interest` | thing | 439 | aspect: whatever is observed or acted on |
| `measurable` | thing | 136 | aspect: whatever has a measure (a quantity, a substance) |
| `collection` | thing | 77 | aspect: whatever has members (a system of devices, a campus, a list) |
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
| `privacy` | 847 | 114 | 0 | purposes, processing, legal bases, data categories, consent, measures, risk |
| `rights` | 30 | 35 | 40 | policies, permissions, prohibitions, duties, constraints |
| `communication` | 43 | 49 | 13 | messages, notes, threads, annotations |
| `sensing` | 158 | 46 | 4 | observations, actuations, measured properties, quantities, substances |
| `devices` | 1303 | 146 | 555 | equipment, systems, sensors, actuators, data points, functions, commands, states |
| `places` | 276 | 128 | 0 | sites, buildings, storeys, rooms, zones, regions, geometry |
| `time` | 20 | 64 | 15 | instants, intervals, durations, calendars |
| `agents` | 127 | 243 | 2 | people, groups, organizations, roles, membership, contact details |
| `actions` | 282 | 125 | 0 | what is done and what happens, who did what |
| `records` | 209 | 444 | 53 | documents, datasets, catalogs, creative works, media |
| `core` | 151 | 476 | 430 | the top of the tree, collections, enumerations and structured values with no domain of their own, datatypes |

- classes with no module: 0
- classes whose nearest module roots disagree (the first in the list above takes them): 11
  - communication + actions: 3 (confirm_action, inform_action, rsvp_action)
  - commerce + sensing: 2 (dietary_supplement, drug)
  - commerce + core: 1 (product_collection)
  - privacy + agents: 1 (legal_agent)
  - travel + commerce: 1 (ski_resort)
  - commerce + actions: 1 (sell_action)
  - health + agents: 1 (hospital)
  - health + commerce: 1 (dentist)
- properties used on classes of several modules (in the module of the nearest class above them all): 239
- properties that name no class they apply to (placed by their vocabulary's subject): 416
