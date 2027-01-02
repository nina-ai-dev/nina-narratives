# Nina's ontology

Abstract knowledge that belongs to Nina's persona, by reasoning domain. Top-down: the knowledge first, then its
consistency, then simulation, and only then its use by a composition or a plugin. Compiled with metisc and simulated
in the metis shell (metispy). Level 1 of it runs in the home director (`devices/director`).

| Domain | It knows | Needs |
|---|---|---|
| `classes` | what there is: one tree, and which classes are never the same thing. Its facts are derived (see below) | - |
| `behavior/qualities` | what can be observed and changed about a place, in levels; how it travels between here, beside and outside | - |
| `policy/evidence` | which source is believed over which; what a disagreement means | - |
| `behavior/activity` | what can be done to a class and which deeds are easily taken back; coming, going on, over, waiting; what follows what; what a part of the day is for; what is used up | classes |
| `behavior/influence` | what an occurrence does to a quality and what it cannot bear: causes, clashes, warnings, doubts | classes, qualities, activity |
| `behavior/remedy` | what would help, derived from what things do | classes, qualities, activity, influence |
| `behavior/agency` | who may do what; what becomes of her own ideas | classes, activity |
| `behavior/meaning` | how a concept from outside is tied to a class | classes |
| `behavior/pick` | a value only the person can choose (a slot of a thing), asked by her rules: the world counts the values, a card asks; one is no card, none is said (choice-cards) | classes |
| `behavior/reach` | a word of hers to an agent goes to a contact point of the channel the deed uses (mail address, phone number): with none named she asks a pick; one is taken, none is said | classes pick |

## One tree

Her ontology and the united vocabulary her classes are cut from are one folder (since 2026-12-14):

| Where | What |
|---|---|
| `ontology.llp`, `classes/` | what her images compile: her units, and the class tree derived from the vocabulary (`sub_class`, `disjoint`; `above` is a class and everything above it) |
| `behavior/` | her reasoning: qualities, activity, influence, remedy, agency, meaning, pursuit, attention, plan |
| `policy/` | her trust and its grounds: `security` and `evidence` (her units), `privacy` and `rights` (modules of the vocabulary) |
| `logic/`, `layers/`, `base/`, `domains/`, `cuts/`, `fixture/` | the united vocabulary (VOCABULARY.md): about 5,000 classes in modules by domain, the logic member, the cuts an image compiles |
| `tools/`, `vocabulary.py`, `model.py` | the vocabulary's tools and its consistency check |

A unit is found by its own `NAME/NAME.llp` at the root or one group down (`units.py`; her hosts the same: nina-live
`core/units.go`, metis-runtime `ontolink`), so a unit may move between groups and nothing that reads it changes.
A group holds modules of the vocabulary and units of hers side by side; a module is the one whose own file declares
`types (class property value datatype).`

## The classes come from the united vocabulary

`classes/facts.llp` is not written by hand any more: it is the cut `cuts/nina` of the united vocabulary, written in
this unit's form by `tools/cut.py`. A class of hers is added, renamed or
placed there (in the module of its domain, with the note of why), listed in `cuts/nina/cut`, and derived here;
`ontology/vocabulary.py` holds the cut to the whole vocabulary. Three names changed with it: `service` (a class) is
`service_agent`, `gas` is `gas_hazard`, `collection` is `document_collection`; `object` is gone, and what stood
under it stands under `physical_object` or `information`.

## A skill is an interface, and a plugin may name any class of the vocabulary

`provides.yaml` holds her skills. Each is an interface: what a provider of it bridges, and nothing of a provider.

- **Its classes** are hers (the cut her rules compile). A provider names one of them, or any class of the united
  vocabulary that is judged as one: `classes/above.tsv` (derived with the class tree) says for each of about 5,000
  classes the one class of hers it is judged as: what it serves (a luminaire: lighting), else the nearest class of
  hers above it (a bus stop: stop).
- **What goes out** is a deed on a class: the deeds that apply to its classes, and those the skill carries itself.
- **What comes in** are the port rows that name the skill (`skill:` on each row of `carriers`, `stocks`, `plans`,
  `occurrences`, `advice`).

`ontology/providers.py --interface [SKILL]` prints each interface whole, from the tables; `check.py` (section 4)
and `test_providers.py` hold the table to the ontology. A plugin with an adapter and no interface of its own is
still judged: its tools are deeds on classes, asked of her rules as the class each is judged as (nina-live
`core/judged.go`). Rules of its own need a unit linked into her image, which is a release of hers, never an install.

## Each thing said once: the lifting audit

`ontology/lift.py [DIR...]` reads her units (or any rules: a plugin's domains) and lists what could be said once,
higher up: a row a row above it already says (redundant), rows on every child of a parent (one row on the parent),
rows on all but one or two children (near: lifting would say it of those too, so it is a decision, never applied),
and rules that differ only in a constant and say the same sentence (one rule over a variable and a row each). Rules
that say different things are kept apart: what she says is the point of them. `test_lift.py` holds her units to
none of the first, second and last (2026-12-14: the security unit's provider and plugin answers became one rule
each, over `holds_call`; the kitchen's four "nothing is under way" one rule over `goes_on`; ground events and traces
unchanged).

## Layout

    ontology.llp              all eight, in the order of what needs what (include it after your layers and stages)
    <domain>/<domain>.llp     the relations, their closure, the flaw_* relations, the ports, the rules
    <domain>/facts.llp        the knowledge: members and rows
    <domain>/sim/world.llp    the domain alone with only what it needs, for the metis shell
    <domain>/sim/*.repl       traces: scripts of shell commands; *.out is the recorded final state
    sim/                      the same for all eight together
    skills.yaml               Nina's existing skills as deeds on classes
    check.py                  consistency, what is left open, the skills, size; and the gate for a candidate row
    pysim.py                  runs the traces
    gen.py                    every combination of a family through the rules, against an oracle of its own

## Working on it

    ontology/check.py                                  # consistency; exit 1 on a flaw
    ontology/pysim.py [domain|all]                     # the traces, three seeds each
    (cd ontology/behavior/influence/sim && metis world.llp)    # by hand: assert, run, state, events, why
    (cd ontology/behavior/influence/sim && metis world.llp < 01-humid-cooking-here.repl)
    ontology/check.py gate influence 'minds(sleep, humidity, high).'     # a candidate row

A new trace: write the script (`assert` what the world gives, `run 40`, `retract` what the host would take back
between beats, end with `state`), run `ontology/pysim.py --update <domain>`, read the `.out` it wrote, commit both.

## Fed at runtime (RUNTIME.md)

Step 1 is in the SITL, off by default (`sitl/ontology_feed.py`): `ontology: true` in a scenario, or `sitl/run.sh
SCENARIO --ontology`. It only watches: each person's request is asked of the director's own program, and what was done
is noted. What it decides is in the run's log (`"ontology"`); acts, commands and world are the same as with it off, and
a replay is too. Permissions are open (a security ontology will have them): the real origin is logged, not asked.
Only one of the 37 baseline scenarios runs a director that includes the ontology (b01-c02-ventilation), so "the 37 are
the same" says that nothing else broke, not that the ontology works.

## Between language and the domains (LOOP.md)

What a person says that is not a deed (how things are, what they want, what goes on, what is coming) is lifted to
statements of this ontology, stands in her semantic world, and is answered across the units with its reasons;
her own ideas are routed to the tool that carries them out and offered. `LOOP.md` has the design, what is built
(nina-live `core/loop.go`) and what is not.

## Rules of the house

- A notion is defined in one domain. A domain that needs it lists the owner under `% needs:` and never repeats it.
  (Metis has no include-once, so domains do not include each other: `ontology.llp` and each `sim/world.llp` fix
  the order.)
- No individuals. Rooms, devices, people and times are the semantic world's; the rules see classes, qualities,
  levels, spheres, sources, deeds and roles. What two sources disagree about rides beside the atom, not in it.
- What can be derived is not stated: there is no table of remedies.
- A unit has no vocabulary of its own for things of the world, everything it reads is told through a port (the
  dictionaries, a plugin's skills, her semantic world) or the turn, and an input names its subject. Measured, with a
  ledger of what is owed: [GENERALITY.md](GENERALITY.md), `generality.py`.
- Deeds are on classes (`begin airing`), not on devices. Each deed is marked `mild` or `lasting`; an unmarked deed is
  not carried out. An explicit owner request supplies consent at home, and a current objection still requires
  fresh consent (2026-12-02). Nina’s own ideas, indirect proposals and requests from other roles need an applicable
  check that finds no objection or fresh consent. The office requires consent for every lasting deed.
- Every domain says what would make it inconsistent, as Horn rules (`flaw_*`). LLP cannot test absence, so what is
  merely missing is listed by `check.py` and held by default.
- One question a beat. In a beat with a question each reading is spent on one explanation, so every cause comes
  out. A `weigh(..)` left after a beat that ended without an error means the director found nothing against the
  deed. No answer at all (the deed is not marked, or makes no sense on the class) is a decline. Only an error or an
  unfinished beat is a failure, and it fails every act.
- Knowledge grows by a candidate row passing the gate and then a review. Rows that are reasonable and consistent
  may be approved by the agent that proposes them (the user, 2026-12-01); a row the gate reports as changing a trace
  is shown with that change.
