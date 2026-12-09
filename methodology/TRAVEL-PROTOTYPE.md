# Travel: the first field built ontology first

**Prototype (nina-controller, 2026-12-09; branch `ontology/travel`).** It follows
[ONTOLOGY-FIRST.md](ONTOLOGY-FIRST.md): the field, then a provider, its adapter, then her skill. Steps 1 and 3 are
written here; 2 and 4 are coding tasks.

## 1. The field (done, this branch)

| | In the ontology | Why |
|---|---|---|
| A trip | `journey`, an activity | it comes, goes on and is over like any occurrence, so "a journey is coming" needs nothing new |
| Finding a connection | no deed: a read | a timetable's answer is a statement of its carrier |
| Reserving a place | `reserve journey`, lasting | it binds the person; held and weighed even for the owner |
| Giving it back | `release journey`, lasting, undoes reserve | as binding as reserving |
| Her own idea to reserve | suggested only | `barred(nina, reserve)`: never done by herself, nor by a routine, a guest or a service |
| Paying | not a deed | absent from the table, so never carried out |
| Beginning, ending a journey | unmarked | the person's own |

Its entities and how they relate are in `ontology/fields/travel.yaml`, derived from the docs and sources of five
OpenClaw skills (bahn, bvg-route, a-nach-b, aviationstack-flight-tracker; amadeus-flights from its registry page
only, its source being gone from the registry). They were read as text and never run: the registry marks four of the
five as suspicious on one scan or another. From them: `stop` (a place), `leg` (a journey in small), `departure` (a
carrier's run, a phenomenon), `disruption` (a phenomenon), `ticket` (a record); the carrier is a `service`, a price
or a timetable's answer a `statement`. All five only read: none reserves. Two things the field needs that the
ontology cannot say yet are listed there under `open`.

Traces: `ontology/agency/sim/130` to `133`. Not on main: the composed images must be re-pinned by a certification
run first.

## 2. The provider (to write): `nina-travel-plugin`, an agent-loop plugin

A WASM module on her contract with tools only: no card, no rule domain, no settings but an optional home stop. Read
only in its first version.

- Source: Transitous (api.transitous.org, the community's MOTIS server over open timetables, many countries, no
  key). Its geocoding answered a request from here on 2026-12-09; its usage policy must be read before release, and
  the module names itself in its User-Agent.
- Tools: `travel_stops(text)` → stops and stations by name; `travel_connections(from, to, at, arrive_by)` →
  journeys with their legs (line, departure, arrival, platform, delay when known).
- No reserving in version 1. When one is added it is a separate tool with `{deed: reserve, class: journey}`, so
  her rules are asked first (nina-live `app/adapter.go`).

## 3. The adapter (written with the field): the plugin's `ontology.yaml`

```yaml
ontology: nina_ontology
entities:
  stop: {class: place}
  connection: {class: statement}     # what the timetable says, with its carrier as the source
  leg: {class: journey}
tools:
  travel_stops: read
  travel_connections: read
provides: {travel: [journey]}
```

`ontology/providers.py --strict` accepts it against this branch.

## 4. Her skill (to write)

No rule domain for reads: her tasks' agent calls the tools ("find me a train to Cluj on Friday morning", "when do
I have to leave for the 14:00 meeting in town"). Two things are hers, not the plugin's:

- `travel` in her skills' table (ONTOLOGY-FIRST step 2), tied to `journey`;
- a journey the person settles on becomes an agenda entry (`add appointment`, mild, existing), so that "a journey
  is coming" reaches her rules through the agenda she already reads. No second calendar.

## Tasks for claudia

1. `nina-travel-plugin`: the module, its two tools against Transitous with recorded answers as test data, the
   `ontology.yaml` above, a release, a marketplace entry after review.
2. The certification run that re-pins the images for `ontology/travel`, then its merge.
3. A case in the test suite: a task asked for a connection calls `travel_connections` and is not asked of the gate;
   with a `reserve` tool stubbed in a fake plugin, the owner's request is held and weighed, a guest's turned away.
