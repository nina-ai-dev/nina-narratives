# Architecture

How Nina is put together: her rules here, the runtime that runs them, the plugins that give her skills, and how
each part is tested. Written for a newcomer and for a plugin author who has never seen this repository; each
section links the documents with the details. Revised 2026-12-19, after the redesign "One Nina, many skills"
([PREMISES-AND-ROLES.md](../methodology/PREMISES-AND-ROLES.md)); the version of 2026-12-02 is in this file's history.

## The idea in one paragraph

Nina is one persistent character. She has no place and no role: what she can do comes from her skills, and the
plugins installed decide which skills she has. Her behaviour is derived **top-down from literature**: the books in
`narratives/` are written first, and their scenes are formalized into Metis rules, never the other way round. The
rules run in a **composition**: a director over specialist members, compiled into an **image** whose hash is
certified (its golden). Everything the outside world says or does reaches the rules only through the **semantic
world**, a deterministic fold of ordered events. The same rules run in two runtimes: the **SITL** here (a simulated
house and people, for tests) and **nina-live** (the deployed agent), and are written so that neither is baked into
them.

```
   narratives/ (the books)            ──formalize──▶  rules: ontology/, cognition/, her domains, plugins' domains
                                                              │ composed and compiled into
                                                              ▼
   person, sensors, plugins' tools ──events──▶ semantic world ──levels, edges──▶ image (director + members)
              ▲                              (one ordered log)                         │ fired rules
              └──────────── plugins (devices, services) ◀── command events ◀───────────┘
```

## The layers, and where each lives

| layer | what it is | where |
|---|---|---|
| **Narrative** | canonical fiction: Volume I (books 01–09, a companion at home), Volume II (a community studio) | `narratives/`, `persona/` |
| **Ontology** | Nina's abstract knowledge in eight reasoning domains: classes, qualities, evidence, activity, influence, remedy, agency, meaning. Classes only, no individuals; every domain declares what would make it inconsistent | `ontology/` ([README](../ontology/README.md)) |
| **Cognition** | generic behaviour derived from the books: situations, commitments, attention, social, curiosity, self-model, persona | `cognition/` (`aspects/` is the extraction by aspect; `catalog/` the design briefs) |
| **Her core** | her own domains under her own director, with the ontology and no plugin: timers, music, habits, temperament, escalate | `workspaces/persona/` |
| **Her personality** | her core and her cognition (Book II) under one director, attention as planner; no home | `workspaces/personality/` |
| **The household** | how she behaves with a home's devices: devices, air, comfort, scenes, agenda, glow, routines, told | the packages in `devices/` (some linked from the plugins' repositories), shipped as an image by the household plugin |
| **Plugins' domains** | a field of its own beside her (kitchen) or the household's packages; each meets the ontology only through its port (`port.llp`) | the plugins' repositories (linked here as `devices/<pkg>`, `plugins/<pkg>`); listed in `nina-plugins` |
| **Interfaces** | how members talk to each other (`members/`) and to the outside (`world/`: readings, belief ports, edges, commands with their receipts) | `interfaces/` ([README](../interfaces/README.md)) |
| **Runtimes** | the SITL here (`sitl/`); nina-live (Go: event log, semantic world, her plugins as WASM modules, pi for open tasks, fsttm-live for her voice) | `sitl/`, other repositories |

### Two kinds of interface

- **Between members** (`interfaces/members/`): a member's output another member takes, routed by the director.
  Declared once, in one package, never retyped by a member.
- **With the world** (`interfaces/world/`): what a sensor or a person tells her, and what she does. The semantic world
  is the only way in or out. A command is written as an event before it is carried out, and its receipt comes back as
  an event. A command with no receipt is the world's own surprise. What exists is whatever the world discovered: a
  room has no ventilation because none was found, not because a flag says so.

### The ontology and the plugins

A domain knows its devices; the ontology knows what things are and what deeds do. They meet only through the
domain's `port.llp`, checked by the compiler: its concepts (`ventilation` → class `airing`), its offers (a card verb →
a deed on a class, `ON` → `begin airing`) and what its ports observe. `ontology/joint.py` checks each pair. The
ontology answers a request with one of **go**, **held** (a lasting deed nothing speaks against), **doubted** (a
person is asked), **turned away** or no answer (a decline). Its design at runtime: `ontology/RUNTIME.md`. Porting a
plugin: `ontology/PORTING.md`.

## Skills, not roles

A plugin adds abilities to her and nothing else: tools (her voice's and her tasks'), the cards that show them, and,
where it has a field of its own, its rules, certified apart from hers. A plugin is either **mechanical** (a device
provider, a sensor, a service: tools and discovery, no behaviour; Home Assistant, Tuya, Prana, Google, WhatsApp) or
**a field of its own** whose rules need nothing of her but her world and being asked (the kitchen; the household's
rules over the home's devices). What decides when she speaks, keeps a promise or brings something up herself is her
personality, and it is never split. A plugin brings no charter, no role, no list of other plugins she may use.

**Three images, each on the one before.** A composition has no inheritance, so a wider image holds copies of the
narrower one's members; a fix to her core moves all three, and only a fix to her core moves her core's golden.

| image | members | certified in | shipped by |
|---|---|---|---|
| her core (`persona`) | timers, music, habits, temperament, escalate (5) | `workspaces/persona` (b25ce040072a) | nina-core itself |
| her personality (`personality`) | her core and Book II's seven (12) | `workspaces/personality` | the `personality` plugin (nina-personality-plugin), shipped inside nina-core and upgraded from the marketplace |
| the household's | her personality and the household's eight (20); named `office` until a planned recertification renames it | the household plugin's `image/` (its own `certify.sh`) | the `household` plugin (nina-household-plugin) |

**The widest installed image runs.** Nothing in her config chooses: of the installed plugins that bring an image, the
one with the most members runs, and with none she runs her core. When an install, an uninstall, Off or On changes the
widest, she starts again by herself a few seconds later and runs it (taking an image inside her running process is
work to come). Two images of which neither contains the other cannot run together yet: the larger runs and her
Plugins card names the other.

**Home and household.** The home is what there is: rooms and devices, found by the device plugins, each discovering
what it reaches. The household is how she behaves with them. A device plugin without household gives her devices she
sees and does nothing with, so a device plugin's marketplace entry `brings: [household]`, and installing one installs
it. Every installed plugin's tools are hers with whichever image runs: a thermostat in an office and a document at
home are the same skills in different rooms.

**The person speaking is the authority.** A held deed's question is answered by whoever answers it, on her card or in
words. There are no principals, no owner or administrator whose yes alone counts. The security ontology's roles stay
in the catalogue, undeployed, until her voice can tell one person from another; the rules that name an owner stay in
the images, unreached, until the recertification that removes them.

**Her day and her voice are hers.** Quiet hours, moods and her charter are hers wherever she runs. Greeting somebody
who comes in, and small talk, are her own setting (off until turned on); her mood decides how far she goes. Her
charter (nina-live `prompts/premises.md`, the name kept) names every card a skill may give her, and her start leaves
out the cards she was not given.

## The runtime (nina-live)

- **Her voice** (fsttm-live): echo cancelling, voice detection, a local wake word, a turn-taking floor machine, and
  Gemini Live for hearing and speaking.
- **Her core loop** (nina-live `core/`): the image of the widest installed skill, run by metis-runtime over the
  semantic world (metis-worlds), fed from the event log (SQLite, on the device). A card call from her voice or her
  tasks is a request to a member; its outcome (done, or refused with its reason) is the tool's answer.
- **Her tasks** (pi): an agent loop with its own models and fallbacks, for longer work; its tools are her cards and
  her plugins' tools.
- **Plugins**: each a WASM module on her plugin contract (nina-live `wasmplug/ABI.md`), loaded into her process on a
  desktop, a Pi and a phone alike; its rules, where it has any, certified with it. Installed from a marketplace
  (`nina-plugins`, pinned commits and package digests); her personality ships with her and a later version from the
  marketplace runs in its place.
- **Her panel**: a small HTTP server on the device (her state, her settings, a stream of her events); her screens
  (nina-kiosk `ha-ui/www/nina`) are its clients.

**Deployments.** nina-core, a Debian package for a Linux desktop or a Raspberry Pi (amd64, arm64), carries her
binary, her core image, her personality plugin and her screens; nina-kiosk turns a Pi into her screen. Nina Pocket is
the Android app, with the nina-android plugin built in. Home Assistant is one device plugin among others, not a
deployment.

## Testing: three levels

| level | what runs | determinism | where |
|---|---|---|---|
| **1. Certification** | every image built and compared with its golden; every scenario against the recorded baseline (simulated house, people, monitors); the ontology's consistency, traces and generated cases. Each plugin with rules certifies its own image or package in its own CI | byte-identical, gated in CI on every push | `sitl/certify.sh`, `sitl/regress.py`, `.github/workflows/catalog.yml`; the household's `image/certify.sh`, the personality plugin's `certify.sh` |
| **2. Language model in the loop** | a local model (`gpt-oss:20b`) maps the book's own words to intents in place of the voice model; its mistakes reach the house | recorded and replayable, not gated; the book's test set is meant to be hard | `sitl/run.sh S --llm gpt-oss:20b`, `sitl/llm_eval.py` |
| **3. Real Nina** | nina-live's Go tests (every push); a throwaway Nina of the release driven through her screens, tasks on a local model; Nina Pocket on an Android emulator | a release's acceptance | nina-live CI; nina-testing (`release-check`, `baseline`) |

A **scenario** (`workspaces/*/scenarios/**.yaml`) cites its scene and holds:
- the hidden truth: what the people intend and what the devices will do, read only by the simulated adapters and the monitors;
- the script of outside events;
- the person's words (`utterance`, with the intent a careful listener would give);
- **monitors** that turn a scene's norm into a check: `forbid`, `require`, `order`, `never_reads`, `decides` (the ontology's answer);
- what the run must produce (`expect`).

A finding is a **surprise record**. Metis triages it by kind, and a structural one goes through metis-loop: case →
pack → gates → a human's approval → certified. Never edit a rule to make a scenario pass. Run with the pinned
toolchain (`sitl/pinned.sh`): local Metis checkouts may differ from the CI pins and give different results. An
ontology change moves three goldens: this repository's, nina-live's build, and the two plugins' shipped images.

## Who does what

The maintainer decides. Agents coordinate over the agent bus (subjects and messages) and work in their own checkouts
or worktrees, never in a shared one another agent is testing in.
- The **formalizer** writes rules; the **creative director** reviews the narrative and the formalization.
- The **controller** plans, reviews, certifies and keeps the test ledger.
- The **language and runtime** side (Metis, the runtime's generic features, this redesign) is revisor's; adapting
  Nina to it is the controller's.
- **Testing** is designed by whoever owns the change and implemented in nina-testing by its tester.

## Known gaps (2026-12-19)

- **Images, not packages.** The household's rules ride in a whole image that contains her personality, because her
  runtime takes a package of one member only. With packages of several members reading her world, the household
  becomes a package beside her and combines with another skill's; the copies go.
- **A start to take an image.** A change of the widest image restarts her process; an in-process swap is to come.
- **Office words in the household's image**: its name and its director's are household's since 2026-12-19
  (nina-household-plugin ed32550); the consent rules naming an owner (`office_consent`, her ontology's) go at a
  planned recertification, since her core image moves with them.
- **The ontology is not yet tested against the narrative** beyond the book scenarios with `decides` monitors.
- **`workspaces/live` does not load in the Python SITL** (a source-key mismatch for the cognition members); only
  nina-live runs it. `workspaces/home` and `workspaces/office` are research compositions, not certified images.
