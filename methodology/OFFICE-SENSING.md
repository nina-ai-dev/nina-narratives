# Office sensing: who is here, how sure, and what her rules may read

Status: DESIGN, not implemented, nothing here is validated. Numbers marked *prior* are starting values to be replaced
by calibration on the office's own measurements; none comes from the stories. Subject: office-smalltalk-sensing.

## 1. What changed, and what this is

Measured on the office Pi (2026-12-10, three Bluetooth scans): 71 devices, 65 with random addresses that rotate
about every 15 minutes, 6 fixed (speakers, peripherals). So a person cannot be known tomorrow by a Bluetooth address.
The earlier idea (a person = a weighted set of device sightings) is dropped for Bluetooth. The office network gives a
stable per-network address (presence, no distance). The radar gives physical presence, anonymous.

So this is a model of **occupancy and habit**, not device identification (the maintainer, 2026-12-10: "we just need
habit and occupancy"). What it is for:

1. occupancy: how many people are here, and how sure;
2. habit: when the office usually fills, empties, goes to lunch and comes back, and which unnamed group of regulars is
   in today (people do not come daily; some come in the same periods);
3. presence of a person who opted in: is P here, is P near her.

Nothing here reviews anybody: no report, ranking or measure of a person exists or is derivable by anyone. The groups
are hidden and unnamed: they steer how she behaves, they are never said, shown or attached to names. Habit and
occupancy say when the office is at work better than a calendar's opening hours do, and they come first (section 4.1).

## 2. Sources and what each may say

| source | identity | distance | what it gives the model | kept |
|---|---|---|---|---|
| radar (LD2410C, nina-radard) | none | to her, one target | somebody here; near / not near; still or moving | events, as today |
| Nina Pocket (the person's side) | the person, by their own app broadcasting a presence message | its own RSSI of her advertisement | "I am here"; nearness | seen events of that person |
| office network | none | none | a COUNT of addresses answering | the count only |
| Bluetooth scan | none | RSSI band | a COUNT of devices per band (near, room, beyond) | the three counts only |
| environment (temperature, humidity; the office has no CO2 sensor) | none | none | weak, slow evidence of occupancy | readings, as today |

Rules for the sources:

- An address is hashed at once (core/seen.go, the device salt); a device nobody linked is never written.
- The Bluetooth scan keeps no address and no key at all between scans: only the three counts. Nothing tries to follow
  a rotating address.
- A link is the person's own side and nothing else (the maintainer, 2026-12-10): their phone broadcasts a presence
  message (Nina Pocket). She links nobody from her side: no address of the office network or of Bluetooth is ever
  attached to a person. Stopping the broadcast, or taking the link back, forgets it with what it saw
  (home/devices.go Link).

## 3. The model

Interpretable and small first; a learned model only if it beats this on the office's own counts.

### 3.1 Occupancy: a filter over the count

State `N` in {0..Nmax} (*prior* Nmax 12). Every 10 s:

- **Transition** (birth and death): each person present leaves with rate `mu(part)`, arrivals come with rate
  `lambda(part)`, per day-part and weekday. *Prior*: taken flat, then learned as the smoothed counts of section 3.5.
- **Evidence**, each a likelihood `P(observation | N)`, multiplied:
  - radar: `P(on | N=0)` small (*prior* 0.02), `P(on | N>=1)` rising with N (*prior* 0.85, 0.95, 0.98…): a still
    person may be missed, a second person hardly changes it. It is a presence signal, not a count.
  - linked people present `K` (section 3.2): `N >= K` is certain; beyond that `K ~ Binomial(N, e)` with `e` the
    share of people who opted in (*prior* 0.3, learned).
  - Bluetooth room-band count `B ~ Poisson(a + b*N)`: `a` the room's furniture, `b` devices per person (*priors* from
    the first scans: a from the count when the radar has been off for 30 minutes).
  - office network count `L` (addresses answering on the office network, counted, not kept): `L ~ Poisson(c + d*N)`.
  - **the network and Bluetooth together**: the two counts are correlated through N, each with its own furniture
    (`a`, `c`) and its own devices per person (`b`, `d`). Their correlation over time is what separates people from
    furniture: what rises and falls together in both is people; what stays in one only is a printer or a neighbour.
    `a, b, c, d` are fitted jointly on the pairs `(B, L)` with the radar's empty periods as the zero.
  - temperature and humidity: their drift over 30 minutes, weakly (a room with people warms and dampens). The
    office has no CO2 sensor; none is assumed.
- **Out**: the posterior. From it: `P(N=0)`, `P(N=1)`, `P(N>=2)`, the mean, and how sure (1 - normalised entropy).

Identified plus anonymous never "adds up" to a count: one person may carry three devices or none. Only the
posterior is a count.

Control to beat: the plain rule "somebody is here iff the radar is on or K > 0". If the filter is not better
calibrated than that on the hand counts (section 3.6), ship the plain rule and keep the filter as research.

### 3.2 A person who opted in: here or not

One belief per linked person, as the world already keeps binaries (log-odds, clamped, fading: semworld `odds`):

- their Pocket's presence message is heard (every minute): strong evidence (*prior* +3). Nothing else speaks for
  a person.
- nothing heard: fades to one half with a half-life (*prior* 5 min), so a phone asleep for a minute is not a departure.
- levels at 0.3 / 0.7 as every presence port: away, maybe, here. `came(P)` and `left(P)` are edges of that level, so
  the hysteresis is the levels' own; no separate state machine.

### 3.3 Near her

Only from Pocket: the phone's RSSI of her advertisement, as a reading with the world's RSSI filter (home/devices.go:
noise 36 dB², drift 4 dB²/s). Never turned into metres. Levels are relative to that phone's own history (its upper
quartile = near), because phones differ. One point of measurement gives nearness to her, never between two people.

### 3.4 The hidden groups: which regulars are in

Office presence is not daily: some people come in the same periods. The model keeps that as a hidden graph over
the people who opted in: per pair, shared time `T_ij`, `J = T_ij / (T_i + T_j - T_ij)`, and observed against
expected, `A = T_ij / E[T_ij]`, the expectation from a permutation baseline (each person's presence spans kept,
shuffled among the same weekdays), so that everybody arriving at nine is not a tie. Recurring sets with high `A` are
groups: numbered, never named, never shown. What comes out is one fact for her rules: which group's day it looks
like (`regulars` port, section 4), and through it what the day usually brings (how full, when lunch, how long).
With nobody opted in there are no groups, and the day-type falls back to the anonymous habit of 3.5.

### 3.5 Habit: the shape of the day

Per weekday (and, when groups exist, per group's day) and half hour, from the occupancy posterior (anonymous):

- the smoothed mean and spread: `usual`, `quieter`, `busier`;
- the arrival and departure rates (they feed 3.1's transition);
- **the day's phases**, found from the rates' peaks: `opening` (the morning's arrivals), `working`, `lunch_out`
  (the midday wave of departures), `lunch_back` (the wave of returns), `closing`, `closed` (habitually empty).
  A phase is where the day is in its habit now, from the clock and from what is happening (a wave of departures at
  12:20 is lunch even if the habit says 12:45).

The phases are what makes a greeting sensible: an arrival in `opening` is the day's first greeting; an arrival in
`lunch_back` by someone who was here before lunch is a return, not a new arrival (section 4.2).

### 3.6 Calibration and evidence

- Ground truth: a hand count (a number, no names) noted a few times a day for two weeks, through her panel.
- Scored: log loss and Brier score of `P(N=0)`, `P(N>=2)`; the plain rule beside it. Negative results are kept.
- Parameters and counts live in her data directory on the machine, never in a repository. This file carries priors
  only.

## 4. From signals to ports (the office image's contracts)

The office image's contracts are the household plugin's since 2026-12-19 (nina-household-plugin `image/contracts`, the
image still named office). The model's outputs become world beliefs; an image's contract quantises them into the levels her rules read. Rules
never see a probability or a device. `contracts/presence.yaml` version 2:

| port | key | from | levels (at) | edges |
|---|---|---|---|---|
| `present` (exists) | room | `1 - P(N=0)` | nobody, maybe_someone, someone (0.3, 0.7) | `arose(arrival, here)` when it becomes someone after empty for `greet_after`; `emptied` |
| `company` | room | `P(N>=2)` | alone_or_none, maybe_several, several (0.3, 0.7) | `gathered`, `thinned` |
| `sure` | room | 1 - entropy | unsure, sure (0.6) | none |
| `here` | person | 3.2 | away, maybe, here (0.3, 0.7) | `came(P)`, `left(P)` |
| `near` | person | 3.3 | far, near | `came_near(P)` |
| `near_her` (exists, radar) | none | radar distance | not_near, near | wakes her, as today |
| `usual` | room | 3.5 | quieter, usual, busier | none |
| `phase` | room | 3.5 | opening, working, lunch_out, lunch_back, closing, closed (one of) | `began(phase)` |
| `at_work` | room | 4.1 | idle, maybe_at_work, at_work (0.3, 0.7) | `work_began`, `work_ended` |
| `regulars` | room | 3.4 | none, group_1 … (one of; opaque) | none |

What each may be used for:

- `present`, `company`, `usual`: greeting, small talk, how loud and how long she speaks, what she leaves for later.
  Small talk is for `someone` and not `several` unless spoken to; with `several`, a greeting only.
- `here(P)`: which memories and promises come up ("outstanding promises to their recipients" at the end of the day:
  the recipients who are here), whom an invitation at lunch concerns. She does not say a person's name from sensing
  alone: a name is used once that person has spoken to her or introduced themselves in this visit.
- `near(P)`: only that the person may be addressed quietly.
- None of these gives a role, a permission or an approval. (The owner's paired phone near her, `owner_near`, is no
  consent any more: the runtime's path was removed on 2026-12-19; the person speaking answers.)
- `unsure`: rules that need `someone` wait; nothing is said on a guess.

### 4.1 At work: the low-noise hours

Several people present in a working phase means work is going on, and much of it is remote meetings she cannot
hear about from any calendar (the maintainer, 2026-12-10). `at_work` is believed from `company` (several), the
phase (`working`), and how still the room is (the radar: still targets). While `at_work`:

- no music and no videos started by her, and none offered; what a person asks for by name at her is still theirs
  to ask (her rules judge it as any deed), played low;
- a greeting or a remark only to somebody really near her (`near_her`, or `near(P)`): nothing is said across the room;
- what would be said aloud is kept for later or shown on her screen instead.

This replaces opening hours as the main source of quiet. The calendar's hours (the Google plugin's card) stay as an
explicit override when somebody sets them; unset, habit decides: `closed` is quiet, and `at_work` is low noise.

### 4.2 Greetings that fit the day

- `opening`: an arrival after the office was empty is greeted (as today).
- an arrival while others are `at_work`: greeted only if they come near her.
- `lunch_out`: people leaving are not spoken to; a remark may be kept for their return.
- `lunch_back`: a return is not a morning greeting. She says nothing, or one light word to somebody near, and what
  she kept for them comes up then. The world tells a return from an arrival by `phase` and by occupancy having been
  above zero earlier in the day (for a person who opted in: by `here(P)` earlier today).
- `closing`: the day's outstanding promises to the recipients who are here.

In the ontology: `return` beside `arrival` and `lingering` (greeted, but lighter); `work` as an activity going on
that minds noise, like `meeting` (so one rule holds what is greeted while a gathering or work goes on, unless the
person is near; this also answers the certification finding that she greets into a meeting).

Ontology side (nina-narratives, before the contract): the qualities `presence` and `company` with sphere `here`,
the occasions `emptied`, `gathered`; the providers' readings name their quality (ONTOLOGY-FIRST step 5), so a
scanner, Pocket and the radar are three providers of one quality, merged in the world.

## 5. Privacy rules (binding on the code)

1. Anonymous occupancy works with nobody opted in. Declining changes nothing for a person.
2. Nothing follows a person who did not opt in: no address or key kept between scans.
3. A person who opted in can see what is kept of them and take the link back; it is forgotten with what it saw.
4. A person's seen events are kept for as long as she knows the person (the maintainer, 2026-12-10): no fixed
   expiry. They go when the person takes the link back or she no longer knows them (their entry is forgotten).
5. No ranking, no attendance report, no measure of a person's hours for anybody else.
6. A visible notice in the office says that Nina senses presence, and how to opt in or ask.
7. Whether opting in is a free choice between an employer and employees is a legal question of the place it is
   installed in; it is the installer's to settle, not this design's.

## 6. Building it, in order

1. **Occupancy from the radar, Bluetooth and office-network counts** (anonymous): nina-scand beside nina-radard
   (Bluetooth counts per band and the count of addresses on the office network, posted to her panel), the filter in the world as a `count` belief, `present` from it, `company`, `sure`. The plain
   rule as control. Office scenarios in certification read the levels through `arose`.
2. **Pocket's presence message** (the person's side): the app broadcasts "I am here" with its RSSI of her;
   `here(P)`, `near(P)`. There is no linking from her side and no per-person use of the office network.
3. **Calibration** with hand counts; the comparison report.
4. **Habit** (3.5: usual, the phases, at_work), as soon as two weeks of occupancy exist; then **the hidden groups**
   (3.4) when people have opted in.

Not to build: re-identifying rotating addresses; metres from RSSI; a graph of "who works with whom".

## 7. Open, for the maintainer

- whether she may name a person from sensing alone (this design: no).
