# ontology3: one vocabulary, in modules by domain (experimental, step 2 of 4)

The maintainer, 2026-12-13: rewrite ontology2 into a united vocabulary, without bridges and without provenance
("we will never keep them backward compatible and consistent"), split into modules by domain, and verify
contradictions on the new tree and its relations.

ontology2 holds 24 published files as they are (18 vocabularies and QUDT's six), one member each, every term under
its vocabulary's prefix. ontology3 is built from it and from nothing else: a term is a plain name (`person`,
`sensor_point`, `temperature`, `deg_c_unit`), declared once, in the module of its domain, with every statement any
vocabulary made about it; one tree of classes under one top; no contradiction allowed. No image includes it, and no
rule of hers reads it.

## Where it stands

Step 2 is done: the merge. 11,943 terms (4,960 classes, 2,493 properties, 4,456 values, 34 datatypes) and 79,506
statements, in 16 modules. Every term is declared once; every statement names declared terms of the right type; every
module compiles alone and all compile together.

**It is not consistent yet**, and `check.py` says so (exit 1): the least model of all holds 340 flaws, from a
handful of causes. Removing them, one decision each, is step 3.

| module | holds |
|---|---|
| `logic` | the relations, the rules that say what follows, the flaws (written by hand; no term) |
| `core` | the top of the tree, collections, enumerations and structured values with no domain of their own, datatypes |
| `time` | instants, intervals, durations, calendars |
| `agents` | people, groups, organizations, roles, membership, contact details |
| `places` | sites, buildings, storeys, rooms, zones, regions, geometry |
| `devices` | equipment, systems, sensors, actuators, data points, functions, commands, states |
| `sensing` | observations, actuations, measured properties, substances |
| `quantities` | kinds of quantity, units, prefixes, systems of units, dimensions |
| `actions` | what is done and what happens, who did what |
| `communication` | messages, notes, threads, annotations |
| `records` | documents, datasets, catalogs, creative works, media |
| `rights` | policies, permissions, prohibitions, duties, constraints |
| `privacy` | purposes, legal bases, data categories, consent, measures, risk |
| `commerce` | products, offers, orders, deliveries, payments |
| `travel` | trips, reservations, tickets, lodging, vehicles |
| `food` | recipes, menus, nutrition, places to eat |
| `health` | schema.org's medical and biochemical branch |

`MERGE.md` gives each module's size and counts every statement of ontology2 that did not become one here, by why.

## The format, and the abstract types

A module is `<module>/<module>.llp` (its header: what it holds, `% needs:`), `<module>/facts.llp` (its terms, one
after another: the declaration, then what is stated of the term) and `<module>/sim/` (the module alone, to load).

The logic member declares four types and completes none (`types (class property value datatype).`): its relations
and rules are about a class, a property, a value, a datatype, whatever those are. The modules do the same. A type's
members are given by an **instance**, a file that completes the types for one use:

| instance | completes the types with |
|---|---|
| `terms.llp` (with `world.llp`) | every term of every module |
| `<module>/sim/terms.llp` (with `sim/world.llp`) | the module's own terms and those of other modules that it names |
| `fixture/terms.llp` | a few invented terms, for the rules' own test |

So the same rules read the whole vocabulary, one module, or a small image that takes only the classes it needs:
nothing in a rule names a term. `tools/terms.py` derives the first two from the declarations (Metis lets
`type class {…}` stand once in a unit, and the modules are many); it refuses a term declared twice, a statement that
names an undeclared term or one of another type, and a `% needs:` that is not what the module names.

What the types settle that ontology2 could not: a name is of one type. What one vocabulary called a class and
another an individual is a class; a property never shares a name with a class (`has_<name>`); a statement about a
class itself (`kind_holds(applicable_unit, temperature, deg_c_unit)`) is told apart from one about its instances
(`holds`).

## The check

    METISC=… METISPY=… ontology3/check.py [--flaws]

1. declarations (above), and the instances are current;
2. the logic alone is abstract and nothing else; the fixture, each module alone and all together compile; the
   compiler refuses a statement naming a term its instance does not hold;
3. the rules read alike: on `fixture/`, metispy's tabled SLD solver, metisc's grounding and the least model
   (`model.py`) give every derived relation the same members, and every flaw fires;
4. no flaw in any module alone, nor in all together (the least model). Nothing is accepted: a flaw fails the check;
5. size.

The flaws: a circle of classes, a class under two disjoint ones, a value of two disjoint classes, a property of
both sorts or with a class and a datatype for range, a property whose domains (or ranges) are disjoint, a class
that itself has something by a property of a disjoint domain, and the asymmetric, irreflexive and disjoint
properties. The domain and range flaws are new here: they are how two properties of different meaning that were
merged under one name show.

## The bootstrap, and what is kept

`plan/` (the decisions: names, the top of the tree, the modules), `tools/plan.py` (what they give, `plan/REPORT.md`)
and `tools/merge.py` (writes the modules from ontology2) are the bootstrap's. The keys in `plan/names.yaml` are
ontology2's atoms: they say exactly which term a decision is about. When the result is accepted they are deleted,
with ontology2, and ontology3 is plain text kept by hand, with no trace of where a term came from. `logic/`,
`model.py`, `tools/terms.py`, `check.py` and `fixture/` stay.

    python -I ontology3/tools/plan.py --write    # PyYAML: the plan applied, plan/REPORT.md
    python -I ontology3/tools/merge.py           # the modules' facts.llp and headers, MERGE.md
    ontology3/tools/terms.py                     # the instances

## Next

3. contradiction rounds: one decision for each cause, until the check finds no flaw;
4. the final check, and the bootstrap's removal when the result is accepted.
