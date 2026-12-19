# One Nina, many skills: no premises, no roles

**Decided by the maintainer, 2026-12-19.** This replaces the proposal of 2026-12-04 ("Premises and roles: Nina is
not a house"), which had a plugin *bind* her to a place and give her a role there (housekeeper, community organizer).
That model is withdrawn: it was an experiment, and its remains are cut from the documents and the code.

The maintainer's words:

> generic Nina should have no binding, neither home, neither office, neither suite. So it just starts when we add the
> home plugin. It should be loaded, but no role should be assigned. The home plugin is just ability to manage the home
> automation devices and some skills. If you add office worker on top of home, this brings just some skills how to
> work with the Google Suite documents. […] The principle thinks that there is no predefined role in director.
> Neither role is needed, It's all same person but different skill. We need home skill in Office to check the
> thermostats and other devices, and we need Office skill at home to manipulate the documents.

> office-worker ships 30 domains, and some are identical copies of hers - This is exactly the point. We need to base
> on the skills, not on the roles.

Then, on keeping things apart (2026-12-19): "I wouldn't hurry to retire the household and office worker. Just formally,
it's easier to test and to update when the golden from Nina persona is not moving. because recertification takes half
day. […] they already categorized it as skills in the marketplace. So the probably reason to keep them as skills.
because some user will not prefer the communication manager in their household and want just household plugin to
manage the devices. Other people will prefer to get it chatty, so they add skills from the Office. There will be more
of those cases, for example, like 2 seats dialog in the car." And: "It's better to keep the skills in plugins for the
testing sake." And: "While redesign decide on the fly if the port bottlenecks from the skill into persona, just leave
it in the persona side." Attire stays the person's choice in her settings (its selector), tied to nothing else.

And on the questions asked first: Book II's cognition specialists, "I would put this in Nina own personality"; moods, "The
mood is hers, not household"; who may say yes, "authoritative answer is always the person who's speaking"; and "Her
personality from her activities."

## The model

**One person.** Nina is the same person wherever she runs: her character, her moods, her temperament, her memory and
continuity, and her cognition (Book II's specialists: situations, commitments, social, curiosity, self-model,
attention) are hers, in her own composition, on every machine. Nothing installed changes who she is.

**Her personality comes from her activities.** What she is like grows from what she does: the skills she uses, the
deeds she carries out, the conversations she has, the habits she forms. Her self-model, her curiosity and her habits
read her own record of activity. No role, charter fragment or premises sets them.

**Plugins bring skills.** A plugin adds abilities to her and nothing else:
- tools (her voice's and her tasks'), and the cards that show them;
- its own rules as a package (`module.package`), loaded into her running gate at install and taken out at uninstall
  (the path kitchen's rules already take: nina-live `packageAgain`);
- at most a short note in her prompt saying what the skill lets her do while it is installed, never "who you are
  here".

A plugin brings no composition, no director image, no charter, no role, no premises, no list of other plugins she may
use. Installing, turning on, turning off or uninstalling one takes effect while she runs, with no restart.

**Her place is what her devices say.** Rooms and devices come from whichever device providers are installed (Home
Assistant, Tuya, Prana), each discovering what it reaches. With none installed there is no map, and she is no less
herself. A thermostat in an office and a document at home are the same skills in different rooms.

**The person speaking is the authority.** A held deed's question is answered by whoever answers it, on her card or
in words; that answer counts. There are no principals, no standings, no administrator or owner whose yes alone counts,
and no "owner's phone is near". The security ontology with roles stays in the catalogue, undeployed, until her voice
can tell one person from another.

**Her day is hers.** Quiet hours and the day's occasions are her settings, the same wherever she runs. Her moods are
hers. She escalates on whatever channel she has (a messaging plugin installed).

**Safety stays in her rules.** Every installed plugin's tools are hers. What keeps a deed safe is what already judges
it: her consent rules over the deed and its class, whoever asks, and the plugin's own refusals. No plugin is kept from
starting, and no tool is kept from her, by a place.

## What is cut

| The old model's part | Where it went |
|---|---|
| `binds:` in a plugin's manifest (premises, role, called, charter, map, fallback_map, composition, principals, day, initiative, moods, escalate, tasks) | removed from every plugin and from the manifest reader |
| Choosing a binding at her start; "several plugins bind her, none chosen"; a restart to take a place | removed: nothing binds |
| A director image per premises (office-worker's 30 domains, several byte-identical copies of hers) | one composition, hers; its office-only cognition domains join her own personality; the copies are deleted |
| Role and charter fragments (house.md, office.md; "housekeeper", "community organizer", "communication assistant") | removed: one charter, hers |
| The office's director overlay (`office_director`) | removed: a package proposes deeds only in its own field |
| The premises map (a house by discovery, the studio's fixed map) | her device providers' discovery; a fixed map only as a test's world |
| Principals and standing; "only the administrator's yes counts"; the owner near | removed: the person speaking answers |
| Day, initiative and moods per premises | hers (day and quiet hours in her settings; moods in her own composition); a package may bring up things in its own field |
| `tasks: {plugins, refuse}` and the premises' gate on plugins and tools | removed: every installed plugin's tools are hers; her consent rules judge deeds |
| Her config's `role:` and the harness's `PREMISES=` | removed |
| Certifying a premises image | only her own image is certified |

## The plugins after the cut

| plugin | after |
|---|---|
| home-assistant, tuya, prana | unchanged: device providers, the home's skills |
| office-worker | **kept, as skills**, its own certified image apart from hers (recertifying it never moves her golden): Book II's skill half, commitments (promises and reminders for people), social (confidences in their channel, group turns) and curiosity (research), with the office's documents work; its `binds`, role, charter, principals and its copies of her domains removed. Book II's personality half (self_model, situations, attention, persona) goes to her own composition at her next planned recertification; a part of a skill that bottlenecks on her ports (a commitment's reminder waiting on attention's floor) stays on her side |
| household | **kept, as the home's skills**, with its own image apart from hers: the household day's routines and the home's initiative; its `binds`, role, charter and principals removed; moods.yaml removed (her moods are hers: nina-live `catalog/character.yaml`, her temperament's; it was read by no code). Its home interface and map slots stay where her composition links them for now (a build-time link; moving them gains nothing today) |
| the others | unchanged |

## The work

From a sweep of every repository (2026-12-19). Each phase lands on main with its tests; her start stops reading
`binds:` only once no plugin needs it, so nothing ships half-cut. Her composition changes, so her image's goldens move
with phase 1 (nina-narratives' goldens, nina-live's build, the shipped image), and certification is nina-controller's.

**Phase 1, the cut that moves no golden of hers (nina-live, then the rules at a planned recertification).**
- Her composition stays as certified now; Book II's personality half joins it at her next planned recertification,
  its skill half stays in office-worker. `place_mode`/`place_mood` "supplied by the active premises" are hers.
- The home's interface and map slots become her own files in `devices/` (today symlinks into nina-household-plugin);
  nina-ha-plugin's links repointed to them.
- The deployed rules lose whose-yes-counts: `office_consent`, `consent_office(_idea)`, `by_owner_near`, `not_theirs`,
  the "I am the administrator" intent (`devices/told`). The security ontology's roles (agency `owner member guest`,
  `free`, `may`, `barred`) stay in the catalogue, undeployed, until her voice tells people apart.
- `workspaces/office`, `workspaces/home`'s director, `sitl/certify.sh`'s office images retired.

**Phase 2, her start (nina-live).**
- `app/binding.go` removed (the `Binds` reader, choosing a binding, the premises' image and its certification check,
  the plugin and tool gates, `Premises`, `premisesOf`, `quietAt`, `ownMap`'s premises map); config `role:` removed.
- Her charter: `prompts/premises.md` folded into `personas/nina/persona.md` and `prompts/voice.md`; every
  `{{premises.*}}` slot and `charterSlots` removed (`{{skills}}`, a skill's charter, stays).
- Her store: `choice`, `binder`, `refuses`, `premisesRefuse`, `notStarted`, `takePlace`, "its rules take effect at her
  next start" removed; a plugin's package loaded live as kitchen's is.
- Authority: the person speaking answers. `Cfg.Everybody`/`Trusted`, `Administrator`, `asksAs`, `ErrNotTheirs`,
  `ConfirmOwnerNear`, the `owner_near` consent path removed (`core/told.go`, `yes.go`, `confirm.go`, `gate.go`,
  `quiet.go`, `deed.go`; taps and choices in `cardview.go`, `which.go`). metis-runtime's role plumbing is the security
  ontology's and stays.
- Her day: `Cfg.Quiet` from her settings (no premises' quiet hours); `GreetAfter`/`SmallTalkAfter` (set only by the
  office's day) **to decide**: hers, or removed.
- A persona's attire: the person's choice in her settings' selector, as it is; the premises' default (office: work,
  house: weekend) removed.
- `scripts/harness/office.sh`: `PREMISES=` and `role:` removed; its office world stays as a world file.
- Their tests (binding, charter, premises choice, personas' attire, plugintest, told's administrator, `ErrNotTheirs`).

**Phase 3, the plugins and her screens.**
- nina-household-plugin and nina-office-worker kept as skill plugins (their marketplace categories, skills/home and
  skills/office, already say so): their `binds:` blocks, charters, principals and role words removed; their entries'
  lines say skills, not premises (home-assistant's "the home the Household plugin binds" too).
- Until her runtime takes a skill plugin of several members beside her (a package of several members reading her own
  world: the runtime's work), a skill plugin that brings a whole composition is taken whole, with no role.
- The five persona plugins: their `{{premises.*}}` slots removed.
- nina-kiosk: "not started by her premises" and the premises choice note removed from her Plugins card (and their two
  unit tests).

**Phase 4, the tests and the documents.**
- nina-testing: release-check's premises stages become one Nina with every plugin; S5d's administrator cases and the
  office-worker sunny test retired; the integration workflow stops checking out the two retired plugins.
- Documents: nina-live README, packaging notes, `docs/design/channels.md`, `near-phone.md`; nina-narratives README,
  `docs/ARCHITECTURE.md`, `SECURITY.md`, `CONSENT.md`, `RUNTIME.md`, `SKILLS-AND-PROVIDERS.md`, `OFFICE-SENSING.md`;
  the Nina skill guides (`role/`, `release/`, `persona-testing/`, `plugin-writing/`, `sitl-catalog/`, `SKILL.md`: "home
  and office companion").
