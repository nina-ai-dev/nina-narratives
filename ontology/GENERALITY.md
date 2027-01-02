# Generality: rules over her ontology, fed through the ports

A review of the rules a car adds to her ontology (2 January 2027), the rule it leaves behind, and what is still owed.
The home's units are not reviewed here: they were written under this rule and are the measure.

## The rule

A rule of hers speaks of her ontology and of nothing else: classes, deeds, qualities, levels, spheres, roles,
origins. What is concrete reaches it by an upcasting port, and there are three of them:

| Port | What comes up | Where it is written | Who reads it |
|---|---|---|---|
| the dictionaries | a word or a notion from outside becomes a class of hers (`stands_for`, `above.tsv`: any of the vocabulary's classes judged as one of hers) | `behavior/meaning`, the vocabulary (`base/`, `domains/`), a plugin's `port.llp` | her model's frame, `classes/` |
| a plugin's skills | its verbs become deeds on classes (`does`), its own kinds of thing become classes (`is_a`), its reports become her edges (`raises`, `shows`), its sensors her levels (`measures`, `reads_as`, `signs`) | the plugin's `port.llp` against `ontology/port/port.llp` | her link (metis-runtime `ontolink`) |
| her semantic world | a signal or an entity becomes a level of a quality in a sphere, a thing going on, a state (`level_is`, `going_on`, `at`, `car`, `road`) | a table under `ontology/fields/` (`car-readings.yaml`, `car-conditions.yaml`, `car-amiss.yaml`) | her host's world, from the table, never from code of its own |

So a unit is general when three things hold, and each can be checked:

1. **It has no vocabulary of its own for things of the world.** A part, a fitting, an item, a company, a manoeuvre is
   a class or a deed of hers. A unit's own closed types are its own words only: what she says, the states of one
   reading, the weight of a word.
2. **Everything it reads is told by something that is there for every plugin and every car**: a table of her world,
   the turn (who asks, what came of a deed), a port row, her host's spans, her own kept tokens. Code written for one
   unit is a debt with a way out named.
3. **An input names its subject.** `lock_engaged` hides that it speaks of a lock; no table can tell it and no other
   unit can speak of the same lock. `stands(K, closed)` over a class can be told by any plugin that keeps a lock. An
   input with no argument is about the turn, herself, or the one car, road or trip.

What the rule is not: it does not ask that every unit be folded into the home's. A car has notions a home has not
(the state of the car, the road, the wheel). They are general when they are stated as the home's are.

## How it is measured

`ontology/generality.py` reads the car's director and, for every unit it adds to `ontology.llp`, lists the atoms its
rules read that no rule makes (its inputs), its own closed types, and its inputs with no argument.
`ontology/generality.yaml` is the ledger: what tells each input (`feeders`) or that nothing does (`debts`), which
types stand for things of the world (`things`), which flags hide a subject (`flags`). The check fails on anything new
that is not in the ledger, and on any line of the ledger that is no longer true. So the debts can only go down, and a
new unit cannot arrive with a private vocabulary or an unfed input unnoticed. `test_generality.py` plants one fault of
each kind.

    ontology/generality.py            the table below, and what is wrong
    ontology/generality.py --inputs   every input with what tells it

## Where the car's units stand

On 2 January 2027 (`generality.py --table` for today's):

| | |
|---|---|
| units the car's director adds | 23, with 327 rules |
| atoms they read that no rule makes | 97 |
| of those, told by anything in her hosts | 11 |
| conclusions nothing else of hers reads | 35, of which her hosts act on 3 |
| types of their own that stand for things of the world | 4 |
| inputs that hide their subject | 25 |

The scenes (`workspaces/car/scenarios`, 155) pass, and that says less than it seems: a scene tells a unit's atoms by
hand. A unit whose inputs nothing tells does not work in a car. Two more things stand between these rules and a car,
and neither is a fault of a unit:

- **What her rules keep is lost between two questions.** Fourteen of the units keep tokens (a fault told, a wish for
  later, an account given). Her host keeps them only with `rules.keep`, which is off in every car.
- **Who speaks is not told.** `asker_drives`, `asker_rides`, `asker_unplaced` have no teller. Every rule that gives
  the wheel's word to the driver alone reads one of them.

## Unit by unit

**General as written** (rules over variables of her types; tables say what is particular):
`authority`, `driving`, `outcome`, `credit`, `surmise`, `cabin`, `courtesy`, `moment`, `moot`, `sharing`, `later`,
`location`. What they owe is feeding: `credit` (7 inputs), `sharing` (5) and `location` (1) are told by nothing;
`later` is told by code of its own (`nina-car carcore/later.go`), to be replaced by kept tokens and an edge of her
world.

**General in form, with a vocabulary of its own:**

- `helm`: `manoeuvre` (ten of them) are deeds of driving and belong to the vocabulary as deeds on a class; its four
  inputs wait for the car's assistance signals.
- `wakefulness`: its types are the states of one reading, which is right; the reading (the driver's state) has no
  sensor yet. It is told by a table of her world when the radar is in.
- `latch` is restated: the car's interlock over any deed and class of `fields/car-conditions.yaml`, from which its
  facts are made (`ontology/tools/conditions.py`, held by a test). That a lock is closed is `class_stands(lock,
  closed)` (`interfaces/car/car_standing`), which nothing tells yet.
- `listener`: extends moment's `weight`; small, and fed by nothing (`quiet_for`).

**Says again what a general unit says, in words of its own:**

- `accounts` was in this group and is restated: a class that opens and shuts, a place, how it stands
  (`interfaces/car/car_things`), an origin. What outranks what is evidence's ranking with one row of the car's
  (`told_at_wheel` above `sensed`), the dangerous reading a row on a class. Evidence's own atoms name no thing, so two
  disputes in one beat would mix; the unit concludes the same over a class and a place, and adds the asking once, the
  answer that stands and the warning. It compares the reading and the word itself, which its host had to do before.
- `referent` is `behavior/attention` and `behavior/pick` ("which one?") with eight flags about the thing meant. The
  thing meant is `meant(K)`; whether it can be read or only moved by hand is a row of the plugin's port (`reads`,
  `does`), not a flag.
- `outstanding` was in this group and is restated: what is owed is a deed on a class, done or withdrawn in
  `later`'s words and told in `agency`'s; a stop and a request for the rest are `asked(pause | resume, K)`, the place
  is kept from what happened (`noted(pause, K)`), and the one particular thing, which play is heard as talk, is a
  row. It owes three inputs: `remind_me`, `notice_due`, `in_person`.
- `faults` was in this group and is restated; see below. Two things of it remain: it is a second warning gate beside
  `influence` and `again` (one alert said once in its span), and "silent" against "cleared" is evidence's unread
  against sensed.

**A scene written down** (flags with no subject, placeholders for things, all inference left to a host that would
have to compute each flag): `road_context`. It needs its notion first: what a forecast is of (a quality with an
origin `forecast`, which evidence already ranks, not `range_left`). Until then it is in the image and does nothing.
`confidence` and `audience_leave` were in this group and are restated; see below. What they owe is feeding.

## What this review changed

- **`policy/faults` over her classes.** Its `fault_part` and `fault_set` are gone. The car's systems are classes
  (`car_system < class`, stated in the unit as the cabin unit states its own, so no other image moves); the two
  sets are groups in the tree (`vehicle_control`, `power_unit`) carrying one mark each (`compounds(G, stop)`), and
  "two different systems" is her classes' own `disjoint`. No rule names a system, so a maker's pack brings parts and
  codes and no rule: its part is one of these classes, or a `vehicle_system`. The director's compiled rules grew by
  five in a hundred for nineteen classes.
  Behaviour is unchanged: the eleven trials print the same states but for the names, the sixteen scenes pass.
- **`policy/confidence` and `policy/audience_leave` over her classes.** Their shared notion is one reading of her
  world, `company(K, alone | with_others | company_unknown)` (`interfaces/car/car_company`): who is within hearing or
  sight of a matter of class K, relative to those it is for. What was told in private is `in_confidence(K)`; a thing
  somebody made is a `viewing`, `music`, a `record`. Showing, playing and copying are her own deeds on those classes
  (`needs_leave(D, K)` is the table), held back as `turned_away` and ended by `go(end, K)`. An offer is agency's
  `suggest(D, K)`. Their ten flags and `company_key` are gone.
- **The faults' contract** `interfaces/car/car_faults`, beside the car's state and its things: one vocabulary of
  systems for every source of reports, what her world tells and when, and the two spans.
- **The measure and its ledger** (above), in the quick checks.

## What is owed, in order

1. **The host's half of the faults, from the contract.** `interfaces/car/car_faults` (written with this review)
   says what her world tells: the edges, each over a system of hers, the family of systems (held equal to the
   unit's by a test) and the two spans. The diagnostics plugin's table of codes names a system in these words,
   checked at its build; her host tells the edges from the contract. No name of a part in her host or in a rule.
   Until her host does, the unit's nine inputs stay in the ledger as debts.
2. **Kept tokens.** `rules.keep` in a car, or nothing of fourteen units outlives a question.
3. **Who speaks.** The turn tells `asker_drives` / `asker_rides` / `asker_unplaced` from where the voice came from.
4. **`referent` onto attention and pick, `outstanding` onto commitments and again.**
5. **One warning gate.** A fault's first telling goes through `warning` and `again`, as `fields/car-amiss.yaml`'s
   rows do; what the fault unit adds (worse, back again, gone, left for this drive) stays its own.
6. **The vocabulary.** The car's systems and the manoeuvres move into `domains/vehicle` with their alignment, so a
   plugin's port can name them (`is_a(its_part, braking)`; a port compiles against the cut, and a class stated in a
   unit is not in it) and `above.tsv` judges a pack's unknown part. Done with the cut's keeper: its files are shared.
7. **`road_context`**: its notion first (above), then the rules again; or out of the image.
   **`confidence`, `audience_leave`** fed: the company reading from her world by its contract, and from the turn what
   was told in private, what is asked after, and whose word a leave is.
8. **`later` without code of its own; `credit`, `sharing`, `location`, `listener`, `helm`, `wakefulness` fed.**
