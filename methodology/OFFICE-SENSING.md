# Office sensing: who is here, how sure, and what her rules may read

Status: DESIGN, not implemented, nothing here is validated. Numbers marked *prior* are starting values to be replaced
by calibration on the office's own measurements; none comes from the stories. Subject: office-smalltalk-sensing.

## 1. What changed, and what this is

Measured on the office Pi (2026-12-10, three Bluetooth scans): 71 devices, 65 with random addresses that rotate
about every 15 minutes, 6 fixed (speakers, peripherals). So a person cannot be known tomorrow by a Bluetooth address.
The earlier idea (a person = a weighted set of device sightings) is dropped for Bluetooth. The office network gives a
stable per-network address (presence, no distance). The radar gives physical presence, anonymous.

So this is an **occupancy and co-presence** model, not device identification. Three questions, kept apart:

1. occupancy: how many people are here, and how sure;
2. presence of a person who opted in: is P here, is P near her;
3. co-presence over time (later): which opted-in people are here together more than their schedules explain.

Being here together is an opportunity to meet. It is never stated, kept or used as "they work together".

## 2. Sources and what each may say

| source | identity | distance | what it gives the model | kept |
|---|---|---|---|---|
| radar (LD2410C, nina-radard) | none | to her, one target | somebody here; near / not near; still or moving | events, as today |
| Nina Pocket, opted in | the person, by their own app | its own RSSI of her advertisement | "I am here" while on the office network; nearness | seen events of that person |
| office network, opted in | a person's linked address on this network | none | here / not here | seen events of that person |
| Bluetooth scan | none | RSSI band | a COUNT of devices per band (near, room, beyond) | the three counts only |
| environment (CO2 if added; temperature, humidity) | none | none | slow evidence of occupancy | readings, as today |

Rules for the sources:

- An address is hashed at once (core/seen.go, the device salt); a device nobody linked is never written.
- The Bluetooth scan keeps no address and no key at all between scans: only the three counts. Nothing tries to follow
  a rotating address.
- A person is known only by what they themselves linked (Pocket, or "you may know me by my phone" on the office
  network), and taking it back forgets it with what it saw (home/devices.go Link).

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
  - CO2, when there is a sensor: its rise over 10 minutes against N. Not in the first version.
- **Out**: the posterior. From it: `P(N=0)`, `P(N=1)`, `P(N>=2)`, the mean, and how sure (1 - normalised entropy).

Identified plus anonymous never "adds up" to a count: one person may carry three devices or none. Only the
posterior is a count.

Control to beat: the plain rule "somebody is here iff the radar is on or K > 0". If the filter is not better
calibrated than that on the hand counts (section 3.6), ship the plain rule and keep the filter as research.

### 3.2 A person who opted in: here or not

One belief per linked person, as the world already keeps binaries (log-odds, clamped, fading: semworld `odds`):

- Pocket says "I am here" (on the office network, every minute): strong evidence (*prior* +3).
- their linked address answers on the office network: medium (*prior* +2).
- nothing heard: fades to one half with a half-life (*prior* 5 min), so a phone asleep for a minute is not a departure.
- levels at 0.3 / 0.7 as every presence port: away, maybe, here. `came(P)` and `left(P)` are edges of that level, so
  the hysteresis is the levels' own; no separate state machine.

### 3.3 Near her

Only from Pocket: the phone's RSSI of her advertisement, as a reading with the world's RSSI filter (home/devices.go:
noise 36 dB², drift 4 dB²/s). Never turned into metres. Levels are relative to that phone's own history (its upper
quartile = near), because phones differ. One point of measurement gives nearness to her, never between two people.

### 3.4 Co-presence (later; opted-in people only; aggregates)

Per pair, over at least 4 weeks: shared time `T_ij`; `J = T_ij / (T_i + T_j - T_ij)`; and observed against expected,
`A = T_ij / E[T_ij]`, where the expectation comes from a permutation baseline (each person's presence spans kept,
shuffled among the same weekdays, 1000 times). Only `A` with its interval says "more than their schedules explain";
everybody arriving at nine is not a tie. Groups: recurring sets, same test. Kept as aggregates; the per-person seen
events behind them expire (section 5).

### 3.5 What is usual

Per weekday and half hour: the smoothed mean and spread of the occupancy posterior's mean (anonymous). Gives
`usual`, `quieter than usual`, `busier than usual`, the arrival and departure rates for 3.1, and later a forecast.

### 3.6 Calibration and evidence

- Ground truth: a hand count (a number, no names) noted a few times a day for two weeks, through her panel.
- Scored: log loss and Brier score of `P(N=0)`, `P(N>=2)`; the plain rule beside it. Negative results are kept.
- Parameters and counts live in her data directory on the machine, never in a repository. This file carries priors
  only.

## 4. From signals to ports (office-worker contracts)

The model's outputs become world beliefs; a premises' contract quantises them into the levels her rules read. Rules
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

What each may be used for:

- `present`, `company`, `usual`: greeting, small talk, how loud and how long she speaks, what she leaves for later.
  Small talk is for `someone` and not `several` unless spoken to; with `several`, a greeting only.
- `here(P)`: which memories and promises come up ("outstanding promises to their recipients" at the end of the day:
  the recipients who are here), whom an invitation at lunch concerns. She does not say a person's name from sensing
  alone: a name is used once that person has spoken to her or introduced themselves in this visit.
- `near(P)`: only that the person may be addressed quietly.
- None of these gives a role, a permission or an approval. (The owner's paired phone near her, `owner_near`, stays
  what it is: a decision of its own.)
- `unsure`: rules that need `someone` wait; nothing is said on a guess.

Ontology side (nina-narratives, before the contract): the qualities `presence` and `company` with sphere `here`,
the occasions `emptied`, `gathered`; the providers' readings name their quality (ONTOLOGY-FIRST step 5), so a
scanner, Pocket and the radar are three providers of one quality, merged in the world.

## 5. Privacy rules (binding on the code)

1. Anonymous occupancy works with nobody opted in. Declining changes nothing for a person.
2. Nothing follows a person who did not opt in: no address or key kept between scans.
3. A person who opted in can see what is kept of them and take the link back; it is forgotten with what it saw.
4. A person's seen events expire (*proposed* 30 days); what stays longer is aggregate.
5. No ranking, no attendance report, no measure of a person's hours for anybody else.
6. A visible notice in the office says that Nina senses presence, and how to opt in or ask.
7. Whether opting in is a free choice between an employer and employees is a legal question of the place it is
   installed in; it is the installer's to settle, not this design's.

## 6. Building it, in order

1. **Occupancy from the radar and Bluetooth counts** (anonymous): nina-scand beside nina-radard (counts per band,
   posted to her panel), the filter in the world as a `count` belief, `present` from it, `company`, `sure`. The plain
   rule as control. Office scenarios in certification read the levels through `arose`.
2. **Pocket opt-in**: the app's "I am here" on the office network with its RSSI of her; `here(P)`, `near(P)`.
3. **Office network** for people without the app: a linked address, seen by ARP or mDNS from the Pi.
4. **Calibration** with hand counts; the comparison report.
5. **What is usual** (3.5), then **co-presence** (3.4), each only after the one before has data.

Not to build: re-identifying rotating addresses; metres from RSSI; a graph of "who works with whom".

## 7. Open, for the maintainer

- the retention of a person's seen events (30 days proposed);
- whether co-presence (3.4) is wanted at all, given what it says about people;
- a CO2 sensor in the office;
- whether she may name a person from sensing alone (this design: no).
