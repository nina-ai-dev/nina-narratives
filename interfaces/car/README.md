# The car's world: the contracts

Her semantic world in a car, as contracts in the form of `interfaces/world/` (see [the interfaces' page](../README.md), kind 2): what crosses between her rules and the outside. No Live composition includes this folder.

| Contract | What it tells her rules | Its one authority |
|---|---|---|
| [`car_state`](car_state.yaml) | `car(parked \| started \| driving \| state_unknown)` | the platform's vehicle mode |
| [`car_signals`](car_signals.yaml) | `level_in(quality, area, low \| fair \| high \| unsensed)`; for what the vehicle keeps, whether it is there and which way it can still move | the vehicle, through IVX's projection and no other way |
| [`car_cabin`](car_cabin.yaml) | who is where, what is there to use and permitted, how the people a shared thing reaches stand to it, what somebody said they want, the seat a request came from | IVX and her own core |
| [`car_company`](car_company.yaml) | of a matter that is somebody's, told in private or made by them: `company(class, alone \| with_others \| company_unknown)`, who is within hearing or sight relative to those it is for; whether the thing asked for is somebody's making, and whether its maker speaks | IVX and her own core |
| [`car_reach`](car_reach.yaml) | `reach(free \| at_end \| fixed \| barred \| absent \| unseen)` for what somebody asks to change, and `outcome(asked \| confirmed \| refused \| overtaken \| not_seen)` once it was passed on: one vocabulary for every plugin of the car | the plugin that keeps the thing |
| [`car_faults`](car_faults.yaml) | what the car reports as wrong with one of its systems, as edges, each once | the source of the reports: the diagnostics plugin |
| [`car_things`](car_things.yaml) | of a thing a plugin keeps: `thing_at(thing, place)`, `part_of(thing, whole)`, `stands(thing, opened \| closed \| ajar \| stands_unknown)`, `condition(thing, sound \| worn \| low \| defect \| blocked \| condition_unknown)`, and `asked_of(thing)`, the thing the person named | the plugin that keeps the thing; her core for `asked_of` |
| [`car_standing`](car_standing.yaml) | of the car's things of a class at a place, for her director: `stands_at(class, sphere, opened \| closed \| ajar \| stands_unknown)`, `stands_anew(class, sphere)` once when it moves, and `stands_check(class, sphere)` when the state of the car does | her world, from the signals (`ontology/fields/car-readings.yaml`, `states`) |
| [`car_forecast`](car_forecast.yaml) | `value_moved(class, origin)`: an estimate has changed, or is an estimate no more | whoever makes the estimate; nobody yet |
| [`car_fit`](car_fit.yaml) | of a place of a class: `room_at(class, fits \| no_fit \| fit_unknown)` and `way_out_at(class, ..)` | what measures the car's surroundings; nothing yet |
| [`car_moment`](car_moment.yaml) | `road(calm \| busy \| road_unknown)`, `went_busy` once when it becomes busy, `talking` while she is heard saying what may wait | her world, from the signals; her host, of her own voice |
| [`car_turn`](car_turn.yaml) | what a person's words tell that is no deed: `said_so(class, sphere, stands)`, `fault_ask(car_system)`, `fault_defer_me(car_system)`, `fit_asked(class)`; and which conclusions are for a person to hear, with their weight | the turn: her voice's model names the words, her host makes the atom and adds who spoke |

Where each thing of the car is in the vehicle's signals is not here: it is `ontology/fields/car.yaml`, one table held to the signal set by a test (`ontology/test_car_field.py`). Beside it, held by the same test: `ontology/fields/car-conditions.yaml` (which deed on which class is barred in which state of the car; no column for a person, a seat or a role) and `ontology/fields/car-amiss.yaml` (what stands as it should not; a row is on only by the owner's word, which the row carries; one is: a door open while driving).

A car plugin's own rules are held to `car_reach` by `reach_rules.py RULES.llp`: they include the contract, have no word of their own for a reading of it, do something only on `free`, and answer every member for every verb, each with its sentence. `testdata/reach/climate.llp` is the climate's rules as they stand on it; `opening.llp`, `shade.llp`, `door.llp` and `lock.llp` beside it are examples for a plugin that keeps windows, shades, doors and locks (a shade is drawn and cleared: to her, shading begun and ended).

Three rules hold for all of them, and `test_contracts.py` holds the contracts to them:

- **Read-only.** `commands: {}` and `receipts: {via: none}`. Nothing here denotes a deed.
- **Every reading has its unknown.** A family has a member that means "not known" (`state_unknown`, `unsensed`, `unresolved`, `unnamed`, `company_unknown`), or the reading is withdrawn when it is not known. No rule reads that nothing was told, and nothing she may offer grows when a reading is not known.
- **No name is a source's.** No signal path, frame, or word of whoever fills a port. The adapter that fills a port holds that correspondence, and names itself in her log.

Who reads them: her host in the car, nina-car `core/carcore/carworld`, answers a package's readings from these atoms (the cabin domain of the retired nina-car-plugin was the first reader, and is gone). Her director's driving unit (`ontology/policy/driving`) declares the car's state itself for now, and the test holds the two declarations equal.

[`skills/provides.yaml`](skills/provides.yaml) is the car's skills and carriers, in the form of `ontology/provides.yaml` and read in its place (`ontology/providers.py --provides`): which of her classes a car plugin may provide a skill for, and which port of this world each quality comes in by. No skill in a car carries a deed.

The providers' side of each contract is its `contract:` list. The providers in the car are nina-car `core/carcore/carstate` (car_state) and `core/carcore/cabin` (car_cabin), with the contract's clauses as their tests (they came from the retired nina-car-plugin `world/`).

Her host in a car reads a contract's families and spans from its file: `workspaces/car/domains/contracts` is this folder,
and her car package ships its `.yaml` files there (nina-car `core/carcore/faults` reads `car_faults.yaml`).
