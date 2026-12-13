# Ontology first: fields, providers, skills

**Design (the maintainer, 2026-12-09; written by nina-controller from the repositories' main branches that day).**
Subject: ontology-alignment (s-91d90503). It continues [SKILLS-AND-PROVIDERS.md](SKILLS-AND-PROVIDERS.md) and
[ontology/PORTING.md](../ontology/PORTING.md); where they disagree with this page, this page is newer.

## Why

Nina was built in this order: Home Assistant first, then her own plugins in its place, then the ontology beside
them. The narratives gave the top-down view and the scenarios that held the system steady, but they are literature.
The ontology is the mechanical form of the same view, and it came last, so today it is tied to her rule domains and
not to her plugins. Two things follow: a plugin can bring a capability the ontology has no word for, and a tool of a
plugin can change the world without the ontology being asked.

## The order, for anything new

1. **The field's ontology.** Its classes, deeds (each mild or lasting), qualities and what may never be done, in
   `ontology/`, through the gate, with traces. No provider is named.
2. **A provider.** A plugin that can give what the field needs. Two kinds:
   - an **interface plugin**: a WASM module on her contract, with a settings card and often a place on her screens
     (Home Assistant, Tuya, Prana, WhatsApp, Google, this machine);
   - an **agent-loop plugin**: tools and instructions for her tasks' agent (pi-core), no card. Most of OpenClaw's
     skills are of this kind and can be ported.
3. **The adapter.** The provider's own notions tied to the field: each entity to a class, each tool to a deed on a
   class or to a reading, each reading to a quality. It lives with the provider (`ontology.yaml`).
4. **Nina's skill.** Her rules, tools and card for the field, written against the ontology only. A second provider
   for the same field needs an adapter, not a new skill.

## Where the existing plugins stand

Three ways lead from a plugin to the world. Only the first is tied to the ontology.

| Way | Tied to the ontology | How |
|---|---|---|
| A rule's command (`nina_home_do`, a domain's verb) | yes | the domain's `bridge.yaml`: offers, reports, observes |
| A reading into her world (a line, a home event) | in part | comfort's `observes` names quality, sphere and level; a provider's own readings name none |
| A tool her tasks call (`tuya_control`, `ha_*`, `prana_units`, Google's) | no | the dialogue gate records the call as her proposal and lets it pass (`dialoguegate.TaskCall`); nothing says which deed on which class it is |

| Plugin | Kind | Rule's way | Its own tools | Readings | Adapter today |
|---|---|---|---|---|---|
| home-assistant | interface | lights, air, media, comfort, scenes, glow: bridged | `ha_*`: none | comfort: bridged | `ontology/bridge.yaml`: automations only |
| google-services | interface | agenda: bridged | mail, media: none | - | `ontology.yaml`: entities (about half with a class), operations as read or write, no deed |
| tuya | interface | `nina_home_do`: through the home's domains | `tuya_devices` read, `tuya_control` **writes, no deed** | temperature, humidity, battery: no quality | none |
| prana | interface | `nina_home_do`: air | `prana_units` read | fans, outside temperature: no quality | none |
| host | interface | none (refused) | `host_temperature` read | machine temperature: overheating is a class, the reading names none | none |
| communication | interface (channel) | none | none | messages in: no class | none; `tell`, `publish`, `invite` exist as deeds, the bridge is undecided ([COMMUNICATION-BRIDGE.md](../ontology/COMMUNICATION-BRIDGE.md)) |
| nina-android | interface | music backend | opening things (a page, a map, a dialer) | - | none |
| household, office-worker, personas | knowledge | their domains: bridged | - | - | their bridges |

The skills' names in `provides:` (home, agenda, media, mail, channel) are a second vocabulary beside the classes.
Nothing ties `agenda` to `appointment` and `entry`, or `mail` to `record` and `publish`.

## The refactoring

Each step keeps the test suites and the certified images as they are, or says why one changed.

1. **One adapter format** (`ontology.yaml` beside `plugin.yaml`, Google's as the start): `entities` (class),
   `tools` (each `read`, or a `deed` on a `class`, or `own: state`), `readings` (quality, sphere), `provides` (the
   skill). `ontology/providers.py` reads every marketplace plugin's adapter against the ontology and lists what is
   untied. It reports first, and fails once the list is empty.
2. **Skills in the ontology.** `ontology/skills.yaml` comes back as the skills' table: each skill, the classes and
   deeds it is about, its port. `provides:` names are checked against it. (PORTING.md emptied the old file of the
   domains' verbs; this is a different content under the old name.)
3. **Adapters for the six interface plugins**, in the order tuya, prana, host (small), then home-assistant's own
   tools, Google's mail and media, and communication once its bridge is decided.
4. **A task's tool is judged as its deed.** The gate looks the tool up in its plugin's adapter: a read passes; a
   deed is asked of the director like her own proposal (mild, lasting, consent); a tool with no adapter entry is not
   offered to her tasks. This is the step that changes behaviour, and it lets her do less, never more.
5. **Readings by quality.** A provider's reading names its quality and sphere, so the world's `became` and
   `level_is` come from any provider, not from comfort alone.

Steps 1 to 3 change no behaviour. Step 4: a tool without an adapter entry is hidden from her tasks (the maintainer,
2026-12-09).

Done (2026-12-09): step 1 (`ontology/providers.py`); step 2 (`ontology/provides.yaml`: her skills, each with its
classes, deeds and port; a plugin's `provides:` is checked against it); step 3 (adapters released: tuya 0.5.5,
prana 0.3.1, host 0.3.1, home-assistant 0.5.2, google-services 0.8.1, communication 0.4.5: its classes only; search
0.1.0); step 4 (nina-live e05f5e9: `app/adapter.go`, `core/deed.go`; with the home's gate off nothing is asked and a
deed's call passes, hiding holds either way); step 5 as far as the ontology goes (below).

Step 5, what was found: a reading already reaches her world whoever provides it. A module's `nina_home_discover`
puts a device of a known kind in the home's map (a thermometer with its temperature and humidity), the semantic
world reads it and makes the levels, and a domain's ports observe them. So no new path is needed. What was missing
is the table of those ways in (`provides.yaml` `carriers`), against which each plugin's `readings` are now checked,
and the list of what has no way in: of the six qualities, light, noise and freshness have no carrier, and presence
has one (the lights' port) that no plugin's adapter claims. To verify in code (claudia): that prana's outside
temperature really reaches air's `out_cold`, and that the radar's presence is named by its provider.

Step 5, the other half (2026-12-10). What reached her world reached its members' ports (comfort, air, the lights),
never her director: a question went to it with "quiet" and "owner near" only, so `level_is` and `became` never came
from a home's sensors, and her planner knew only what the asker said. Now each carrier says how its member's levels
read as the quality's (`provides.yaml`, `reads:`), and nina-live (`core/levels.go`) gives them with each question,
tells a known level's change as `became`, and plans from them. What her rules conclude from an edge is journaled
(stream ontology, kind level): saying or doing it is a later decision. Still with no way in: light, noise and
freshness.

Step 5, a pantry (2026-12-10). A supply short or restocked is an edge of a class, not a level of a quality, and no
member of her home reads it: a provider's read tool does. So it has its own row kind (`provides.yaml`, `stocks:`):
a plugin names the tool and the list of its answer that holds what runs low (`ontology.yaml`, `stock:`), her host
asks it at a few moments (never in a loop), gives `short(S)` or `have(S)` as the reading and tells `short(S)` and
`restocked(S)` when it changes. The kitchen is the first: Grocy's products under their minimum, as food. Known
limit: Grocy does not say which of its products are food, so a household supply kept there is read as food too.

Step 5, a week's plan (2026-12-10). A supply short matters for what is coming, and nothing said a cooking was coming
but a held thing's own edge. So what is planned has its row kind too (`provides.yaml`, `plans:`): a plugin names the
read tool of its plan (`ontology.yaml`, `coming:`), and what is planned for today is `coming(C)`, a reading for her
director and her planner. A stock still short is told again when something becomes coming. The kitchen is the first:
Mealie's meal plan, as a cooking. What her rules conclude from it she says: her director's proposal of an entry
becomes a note to her voice at her ordinary level, and she offers to put what is short on the list; she adds
nothing before a yes.

The united vocabulary (2026-12-13). Her classes are now a cut of one vocabulary of about 5,000 classes
(`ontology3/`), and an adapter may name any of them: an entity's class, a tool's, a reading's, a skill's. Each is
judged as one class of hers (`ontology/classes/above.tsv`: what it serves, else what is above it), by
`providers.py` when the plugin is checked and by her host when her rules are asked (nina-live `core/judged.go`).
So a provider with kinds she has no word for (a luminaire, a ceiling fan, a radiator) names them as they are, and
needs a class of its own (`classes:`) only for what the vocabulary lacks too (a dehumidifier, a television). The
skills in `provides.yaml` are interfaces: each one's classes, deeds and port rows (`providers.py --interface`).
Three tiers follow: a plugin whose rules are linked into her image (an interface unit of ours: a release); a plugin
with an adapter only, judged by her rules through the classes it names; a plugin with no adapter, hidden.

Open: the marketplace's check requiring an adapter (`providers.py --strict` in nina-plugins CI).

## Agent-loop plugins: a first selection

Chosen by field, each a field Nina's narratives already reach for. The OpenClaw names are from the community list
(awesome-openclaw-skills, read 2026-12-09; none reviewed or run yet, and the list itself warns about unsafe skills).
Every one is a port to review, not an install.

| Field | The ontology needs first | Reads | Deeds (consent) | OpenClaw skills to port from |
|---|---|---|---|---|
| Travel and transport | journey, leg, stop, departure; `coming`/`ahead` for a trip as for an appointment | connections, prices, delays, flight status | reserve (lasting); paying is never hers | amadeus-flights, aviationstack-flight-tracker, bahn, anachb, bvg-route |
| Stays | stay, as a journey's part | prices, availability | reserve (lasting) | amadeus-hotels |
| Shopping | the shopping list is already `entry` of `supply`; order, parcel | lists, order history, a parcel's way | add entry (mild); order (lasting); paying never | anylist, amazon-orders, atoship (tracking only) |
| Cooking | kitchen exists (`plugins/kitchen`) | recipes, a meal plan | add entry to the shopping list | cookidoo, bring-recipes |
| Calendars beyond Google | none: `appointment`, `entry` | events, tasks | add, remove (as agenda) | caldav-calendar, calendar-scheduling, fastmail |
| Notes and documents | none for reading: `record`, `statement`; keep and find again | notes, pages | add record (mild), remove (lasting) | better-notion, bookstack, anki-connect |
| News and feeds | statement with its source (evidence: who is believed) | feeds, headlines | none | blogwatcher, bbc-news |
| Weather for a place away | weather classes exist | aviation and trip weather | none | aviation-weather |

Travel is the first to build, as the maintainer's example: the transport ontology, then one provider (a rail or
flight search, read only), its adapter, then her skill ("when do I leave", "find me a train on Friday"), and
reserving last, behind consent.

## Open

- The communication bridge's scope (three options in COMMUNICATION-BRIDGE.md).
- Where an agent-loop plugin's code runs: a WASM module with tools only, or instructions plus her existing web and
  MCP tools. The second needs no code for read-only fields.
