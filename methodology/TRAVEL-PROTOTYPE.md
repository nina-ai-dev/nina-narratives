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

Traces: `ontology/behavior/agency/sim/130` to `133`. Not on main: the composed images must be re-pinned by a certification
run first.

A disruption and a journey: `spoils(disruption, journey)` in influence (the maintainer, 2026-12-09). A disruption
reported while a journey is coming, or a leg under way, gives `threatened(journey, disruption)`: a warning to the
person, nothing done. Rain foretold threatens no journey; a disruption with nobody travelling is nothing. Traces
`ontology/behavior/influence/sim/40` to `43`; a new flaw `flaw_spoil` (it spoils its own kind, or what never occurs).

## 2. The provider (written): `nina-travel-plugin` 0.1.0

A WASM module on her contract with tools only: no card, no rule domain, one optional setting (another MOTIS server).
Read only.

- Source: Transitous (api.transitous.org: the community's MOTIS 2 server over open timetables, no key). Its usage
  policy (read 2026-12-09) asks for an open-source, non-commercial client that names itself and stays light: the
  module's User-Agent says its name, version and repository, each answer names Transitous as its source, and it
  asks for at most 300 journeys a day. GPL-3.0, as nina-live.
- Tools, named after the field's operations: `travel_stops(text)`; `travel_journeys(from, to, at, arrive_by)` →
  journeys with their legs (means, line, direction, carrier, platforms, delay, cancelled, walk, disruptions);
  `travel_departures(stop)` → the next runs from a stop, planned and expected.
- Tested in her own module host on invented answers, and once against the real service (Berlin to Leipzig).
- No reserving. When one is added it is a separate tool with `{deed: reserve, class: journey}`, so her rules are
  asked first (nina-live `app/adapter.go`).

## 3. The adapter (written): the plugin's `ontology.yaml`

```yaml
ontology: nina_ontology
entities:
  stop: {class: stop}
  journey: {class: journey}
  leg: {class: leg}
  departure: {class: departure}
  disruption: {class: disruption}
  carrier: {class: service}
tools:
  travel_stops: read
  travel_journeys: read
  travel_departures: read
provides: {travel: [journey, leg, stop, departure, disruption]}
```

`ontology/providers.py --strict` accepts it against this branch.

## How it reaches her tasks' agent (pi-core), checked 2026-12-09

Nothing new was needed in nina-live. The path, each step read in its code and run once with the real module:

1. **Install**: `plugin_install travel@<marketplace>` (her settings page, or `/api/do`). The store takes the plugin's
   folder at the listed commit (so `ontology.yaml` comes with it) and its `nina-travel.wasm` from the release of
   that version (`market/market.go`).
2. **Load**: no restart. Her supervisor loads the module in her own process and serves MCP for it
   (`app/modules.go`, `app/supervisor.go`).
3. **Adapter**: `listTools` passes its tools through `tied` (`app/adapter.go`): the three reads go through; a tool
   the adapter did not name would be hidden; a deed would be asked of her rules first (`core.JudgeDeed`).
4. **pi-core**: each task, as it starts, gets her own tools and those of the plugins ready now
   (`Tasks.SetCatalog` in `app/app.go`), less what her premises refuse (`binds: tasks: refuse`). The pi agent
   (`tasks/tasks.go`, sky-valley/pi) calls them as any tool. Her charter gets the plugin's `line:`
   (`skillsCharter`), so the voice knows to delegate a travel question.

Run: installed from a local marketplace into the app, the module was ready in 0.6 s, `3 tools for her tasks`, no
restart asked, and `travel_stops` answered from Transitous through that path. Not covered by it: a spoken request
end to end, which is a case for the test suite.

## 4. Her skill (to write)

No rule domain for reads: her tasks' agent calls the tools ("find me a train to Cluj on Friday morning", "when do
I have to leave for the 14:00 meeting in town"). Two things are hers, not the plugin's:

- `travel` in her skills' table (ONTOLOGY-FIRST step 2), tied to `journey`;
- a journey the person settles on becomes an agenda entry (`add appointment`, mild, existing), so that "a journey
  is coming" reaches her rules through the agenda she already reads. No second calendar.

- a disruption reaches her world only when somebody tells it: a watch on the journey the person settled on (asking
  `travel_journeys` again before it leaves) that asserts `ahead(disruption, ..)` is the missing piece for
  `threatened(..)` to fire outside a trace.

## Open before it is listed

- Transitous is for non-commercial, open-source clients: the maintainer's word that Nina's use fits is needed
  before the plugin is published and listed. Otherwise `base` points at a MOTIS server of our own.
- The plugin's licence is GPL-3.0 here, unlike the other plugins: Transitous asks for an open-source licence.

## Tasks for claudia

1. The certification run that re-pins the images for `ontology/travel`, then its merge.
2. Cases in the test suite: a spoken travel question is delegated and answered from `travel_journeys`, with no
   question to the gate; with a `reserve` tool stubbed in a fake plugin, the owner's request is held and weighed,
   a guest's turned away.
3. `travel` among her skills (nina-live `app/skills.go`), and the watch above.
