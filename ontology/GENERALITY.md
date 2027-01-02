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

On 2 January 2027, before this review and after it (`generality.py --table` for today's):

| | before | after |
|---|---|---|
| units the car's director adds | 23 | 26 |
| rules | 326 | 342 |
| atoms they read that no rule makes | 97 | 76 |
| of those, told by anything in her hosts | 11 | 34 |
| types of their own that stand for things of the world | 7 | 0 |
| inputs that hide their subject | 25 | 0 |

The form is mended; the feeding is not. The scenes (`workspaces/car/scenarios`) pass, and that says less than it seems:
a scene tells a unit's atoms by hand. A unit whose inputs nothing tells does not work in a car. Two more things stood
between these rules and a car, and neither is a fault of a unit:

- **What her rules keep between two questions.** Fourteen of the units keep tokens (a fault told, a wish for later,
  an account given). Her host keeps them with `rules.keep`, from her event log; the owner switched it on for the car
  on 2 January 2027.
- **Who speaks.** nina-core tells exactly one of `asker_drives`, `asker_rides`, `asker_unplaced` with every asking in a
  car. The direction of the voice has to come with the turn from the voice service, which does not send it yet: until
  then everybody is `asker_unplaced`, and what is the driver's alone is given to nobody by voice.

## Unit by unit

**General as written** (rules over variables of her types; tables say what is particular):
`authority`, `driving`, `outcome`, `credit`, `surmise`, `cabin`, `courtesy`, `moment`, `moot`, `sharing`, `later`,
`location`. What they owe is feeding: `credit` (7 inputs), `sharing` (5) and `location` (1) are told by nothing;
`later` is told by code of its own (`nina-car carcore/later.go`), to be replaced by kept tokens and an edge of her
world.

**General in form, with a vocabulary of its own:**

- `helm` was in this group and is restated: what a driver may wish of the driving is a deed of hers on a class
  (`lower driving_pace`, `begin left_turn`, `begin overtaking`, `end driving_on`; `classes/car.llp`), and which two cannot
  both be meant follows from `undoes` and `disjoint`. No deed applies to these classes, so a port that offers one is
  refused by the compiler and `helm`, which asks who is at the wheel, is the one way to them. Its four inputs wait for
  the car's assistance signals; the words for a wish come with them, as a port's dictionary, and not as a host's code.
- `wakefulness`: its types are the states of one reading, which is right; the reading (the driver's state) has no
  sensor yet. It is told by a table of her world when the radar is in.
- `latch` is restated: the car's interlock over any deed and class of `fields/car-conditions.yaml`, from which its
  facts are made (`ontology/tools/conditions.py`, held by a test). That a lock is closed is
  `stands_at(lock, place, closed)` (`interfaces/car/car_standing`), the reading `accounts` has too, told by her world
  from a table of states (`fields/car-readings.yaml`).
- `listener`: extends moment's `weight`; small, and fed by nothing (`quiet_for`).

**Says again what a general unit says, in words of its own:**

- `accounts` was in this group and is restated: a class that opens and shuts, a place, how it stands
  (`interfaces/car/car_things`), an origin. What outranks what is evidence's ranking with one row of the car's
  (`told_at_wheel` above `sensed`), the dangerous reading a row on a class. Evidence's own atoms name no thing, so two
  disputes in one beat would mix; the unit concludes the same over a class and a place, and adds the asking once, the
  answer that stands and the warning. It compares the reading and the word itself, which its host had to do before.
  A passenger's word of what is dangerous on the way, against the reading, is a source of the one gate too: the driver
  hears it at once, as a report and under a reading of the car's own (`claimed < unsafe`), and is not asked.
- `referent` was in this group and is restated: the thing meant is attention's `which`, `meant` and pick's `picking` with
  a count of candidates; how it is is `condition_of(K, C)`, whose seat a request came from `asker_seat`, and what only a
  hand moves a row on a class (`by_hand`). It owes one input, `meant_here`; `condition_of` is told of the lamps outside, and acts once a plugin reaches their class.
- `outstanding` was in this group and is restated: what is owed is a deed on a class, done or withdrawn in
  `later`'s words and told in `agency`'s; a stop and a request for the rest are `asked(pause | resume, K)`, the place
  is kept from what happened (`noted(pause, K)`), and the one particular thing, which play is heard as talk, is a
  row. It owes three inputs: `remind_me`, `notice_due`, `in_person`.
- `faults` was in this group and is restated; see below. One thing of it remains: "silent" against "cleared" is
  evidence's unread against sensed.

**A scene written down** (flags with no subject, placeholders for things, all inference left to a host that would
have to compute each flag): `confidence`, `audience_leave` and `road_context`, all three restated; see below. What they
owe is feeding. Whose a thing is, is a reading with its unknown (`maker_of(K, somebodys | nobodys | maker_unknown)`), so
that not knowing is a case of a rule and not a fact that is missing: what was told in private is kept back then. The car
knows no maker and says so.

## What this review changed

- **`policy/faults` over her classes.** Its `fault_part` and `fault_set` are gone. The car's systems are classes
  (`car_system < class`, first stated in the unit, now in her vocabulary: point 3 below); the two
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
- **`policy/road_context` is gone**, and three units say what it held: `policy/forecast` (an estimate she told, and its
  change: a value of a class with evidence's origin `forecast`), `policy/fit` (does the car fit at a place of class K,
  and can its people get out: two readings, not known is never yes), `policy/road_offer` (a yes to what the road offers
  now becomes a driving wish, and helm answers it).
- **`policy/latch` from the one table.** Its facts are made from `fields/car-conditions.yaml`, and a test asks the
  director every cell of that table (`test_car_conditions.py`).
- **`policy/unwatched`**: which classes of deeds a routine may do by itself, and what it may have read out, was a list of
  the host's (nina-car `carcore/routines.go`). It is rows over her classes now, and the host asks: `step_of(carried_out |
  read_out, K)`.
- **`policy/standing`**: how a thing that opens, shuts or locks stands, one family of words for the units that read it.
- **The faults' contract** `interfaces/car/car_faults`, beside the car's state and its things: one vocabulary of
  systems for every source of reports, what her world tells and when, and the two spans.
- **The measure and its ledger** (above), in the quick checks.

## What is owed, in order

1. **The car's state with every deed: done** (nina-core `core/car.go`, `core/whospeaks.go`): every question carries exactly
   one `car(...)`, so what `latch` bars in a scene is barred in a car.
2. **Feeding, by contract.** Every unit's inputs now have a contract under `interfaces/car/` or a word of the turn, and
   the ledger lists the 56 that nothing tells. The faults (`car_faults`) and who speaks are told; then `car_company`,
   `car_standing`, the standing at a place, `condition`, `asker_seat`, `car_forecast`, `car_fit`. One way for all: her
   host reads a contract's families and spans from its file and tells its atoms; no class, system or state is written in
   her host's code.
3. **One warning gate: done** (`policy/concern`). It decides for every source in the car that a warning is said once,
   when it may be said, and again only when it is worse or is back after it had gone; what comes and goes is not said a
   third time on one drive. A source says what it is about, `concern(K, S, G)`, and when a first word of it is due; the
   words are the source's own. The sources today: `faults` (which keeps the order of several, the bundle, and what is
   left for later), `amiss` (`fields/car-amiss.yaml`'s rows, a disputed reading that is dangerous, and a passenger's word of such a danger), and, for what a
   plugin of tomorrow reports, `influence`'s harm and threat and `remedy`'s warning. `again`'s ten minutes are the
   home's gate still: the car's director leaves those rules out. A grave word breaks her own talk off; a guidance word
   passes by and waits for nothing. The state of the driver is none of its sources (`wakefulness`).
4. **The vocabulary: done.** The car's systems, the cable's lock, a seat's place and the things of the road are in the cut
   (`classes/car.llp`, a file only the car includes, so no image of a home moves), and a plugin's port can name them. A
   seat is apart from a mirror: what only a hand moves (`hand_only`: a seat's place, and every system of the car) is never
   carried out on any way to it.
5. **`later` without code of its own; `credit`, `sharing`, `location`, `listener`, `helm`, `wakefulness` fed.**
6. **The size.** This director has 257,667 ground rules. metisc writes two million on the usual stack since metis-lang
   42865af, which the car's package is built with (before: about 270,000; this repository is certified with the one of Nina's
   release, so until that moves the car's director has room for some eleven thousand more here), but a rule after `qui` over (D, K) with no fact to bound it still costs ten thousand
   at once, and her first start grounds them all.
