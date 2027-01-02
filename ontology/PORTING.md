# Plugging a domain into Nina

A domain (a plugin's, or one of her own) shares no type with her rules. It says what it is in her words in one file, its
**port**, and the compiler checks every word of it against her ontology. There is no `bridge.yaml` any more: a folder
that has only one is refused, and told so.

## The files of a domain

| file | what it is | written by |
|---|---|---|
| `port.llp` | what its verbs, notions, reports and sensors are to her | you |
| `port.rows` | the same, as her host reads it | `python ontology/ports.py --write FOLDER` (`METISC` set); commit it |
| `intent.yaml` | its card: verbs, slots, words | you |
| `host.yaml` | only where its rules read something from the plugin's own tools: `readings:`, `told:` | you |

`ontology/ports.py --check` fails when the rows are not their port's, when the card and the port have different verbs,
when two verbs are one deed and nothing tells them apart, and when a sensor is measured that `domain.yaml` does not read.

## A port

```
catalog ventilation_port 1.
include "ontology/port/terms.llp".          % the one include: her classes, deeds, qualities, and the port's own rows

type ventilation_verb < offered {on off}.   % verbs that are deeds of hers; each has exactly one `does`
does(on, begin, airing).
does(off, end, airing).
type ventilation_own < own {query}.         % a question, or a step inside a procedure: she does not weigh it

type ventilation_notion < notion {fan}.     % its notions, each tied to exactly one class
stands_for(fan, broad, airing).             % exact or broad binds; close and related only hint

type ventilation_sensor < sensor {co2}.     % what a sensor measures: quality, sphere, and the level a true reading means
measures(co2, freshness, here, low).
```

`ontology/port/port.llp` lists every row with a line on each. The ones that need thought:

- **Several verbs, one deed** (a timer's SET and ALARM are both `begin timer`): give each its `told_by(verb, slot,
  value)` (`any`: the slot is there), or mark the one she means by default `usual(verb)`. `persons(verb)` keeps a verb
  from her own proposals.
- **Her own proposal's slots.** `filled(verb, slot, what)`: the slot takes the thing her proposal is about. Without one
  the proposal is not carried out: never with an empty or made-up value.
- **What a report is to her**: `raises` an edge, `shows` a reading, `proposes` an idea, or tells that a deed `happened`.
  `gives(report, slot)` is a value that comes with it.
- **A done command** is only *sent*, until a reading shows it. `notes(command, deed, class)` only where done is done.
- **`runs(verb, command)`**: the command of the plugin's own rules, where her host runs them (an installed package).
- A verb that changes something outside is never `own`. No check knows it: whoever reviews the port does.
- **`fired_by`, `approved_for`** are recorded, and no host reads them yet: an `approved_for` row limits no approval.
- **Dropped with the bridges, on purpose:** a concept's spoken labels and a mapping's `cites`; nothing read either. A
  port's source, where it has one, is a comment on its row.

What the compiler says when it is wrong names the row:

```
interface offering: 'on' (type ventilation_verb) has no row of fits       the deed does not apply to that class, or is not marked
interface offering: 'on' (type ventilation_verb) has 2 rows of does       a verb is one deed on one class
'chandelier' is not a class
```

## Rules are written once, over her classes

Before a rule goes into a domain, ask whether it is about that device or about its class. *A thing that goes on in an
empty room is proposed to end* is about every function, so it is one rule in `ontology/`, over the class, and the domain
only says with its port that its fan is an `airing`. A rule belongs in the domain when it speaks of what only the domain
knows: its commands, its modes, its device's own limits. A domain's rules do not repeat consent, ownership, quiet hours
or what to do when a command brought nothing: those are hers, and reach the domain through its port.

A class, a deed or a mark that is missing goes through the gate (`ontology/check.py gate`), with a trace and a silent
counterpart. Ask the user about anything that lets her do more to the world than before.

## What a unit of hers may read

A unit of her own rules is held to the same rule from the other side ([GENERALITY.md](GENERALITY.md)): it reads
classes, deeds, qualities, levels, spheres, roles and origins, and each atom it reads is told by a table of her world
(`fields/`), by the turn, by a row of a port, or by what her rules keep. A unit that needs a fact of a plugin asks for
it as a row a port can give (`is_a`, `does`, `reads`, `raises`, `measures`), never as an atom her host computes for
that unit alone. `generality.py` lists what each unit of a car reads and what tells it; an input nothing tells is in
`generality.yaml` as a debt, and a new one fails the check.

Where a car's unit states classes of its own (`behavior/cabin`: blowing, misting; `policy/faults`: the car's
systems), a plugin's port cannot name them yet: a port compiles against the cut (`port/terms.llp`), and those classes
are not in it. Until they are (GENERALITY.md, what is owed), they come up by her world: a table under `fields/` or a
contract under `interfaces/car/` says which word of a source is which class, and her host reads that table.

## Checked

The domain's image is the same before and after its port changes (a port is no part of it). Its `joint.yaml` plays it
against her rules (`ontology/joint.py`), and her host refuses, where she runs, a port her own rules do not fit.
[ontology/behavior/meaning/PORTS.md](behavior/meaning/PORTS.md) says what common capabilities are in her classes.
