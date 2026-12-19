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

And on what can be a plugin at all (2026-12-19, evening): "Nina can install device plugin, but it does nothing with
them until the household bring the rules how to behave with the devices. split into skill-based plugins is somehow
artificial, and it's only benefit the testing and fixing the bugs. […] if plugin only enables this, it makes no sense,
because plugin then is just the fancy settings. And settings we already have, and it's nina mood which decides how
much nina ingage in conversation. So if the port is bottleneck and we cannot have the skills in the plugin, it's
completely natural to keep it in the Nina's image. […] we can put in plugin some mechanical stuff like home assistants
and sensors. But we cannot split personality without sacrificing consistency."

And, the cost seen (her personality in her own image would move her golden with every fix to it): "My best solution
is to keep personality into plugin. is default into Nina and can be upgraded. test purposes and fixing."

And on where the household's rules live (2026-12-19, night): "ventilation, comfort and scene rules live in the Home
Assistant plugin's repository; -- it's wrong place, because we have two configuration: the Home Assistance, which
provides host topology and access to devices, or small Tuya and Prana plugins, which provides access to devices and
also serves as home topology through their bindings to rule. those two separate home abstraction, and household
should bring on top the behavior and management." The personality plugin's name: `personality`.

And on the questions asked first: Book II's cognition specialists, "I would put this in Nina own personality"; moods, "The
mood is hers, not household"; who may say yes, "authoritative answer is always the person who's speaking"; and "Her
personality from her activities."

## The model

**One person.** Nina is the same person wherever she runs: her character, her moods, her temperament, her memory and
continuity are hers, in her own composition, on every machine. Nothing installed changes who she is. Her cognition
(Book II: situations, commitments, attention, social, curiosity, self-model, persona) is her personality: it is kept
whole, in one plugin of its own that ships with her by default and is upgraded like any plugin, so that it is tested
and fixed without moving her core's golden.

**Her personality comes from her activities.** What she is like grows from what she does: the skills she uses, the
deeds she carries out, the conversations she has, the habits she forms. Her self-model, her curiosity and her habits
read her own record of activity. No role, charter fragment or premises sets them.

**Plugins bring skills.** A plugin adds abilities to her and nothing else:
- tools (her voice's and her tasks'), and the cards that show them;
- its own rules, certified apart from hers, so that changing a skill never moves her golden: a package of one member
  beside her (`module.package`, the path kitchen's rules take: nina-live `packageAgain`), or, until her runtime takes a
  package of several members, a whole image that contains hers (the home's, the office's: see "Three images" below);
- its own settings of her day where it has some (the home's routines, the office's arrivals), as data;
- at most a short note in her prompt saying what the skill lets her do while it is installed, never "who you are
  here".

**What can be a plugin, and what cannot.** A plugin is mechanical (a device provider, a sensor, a service: tools and
discovery, no behaviour) or a field of its own whose rules need nothing of her but her world and being asked (the
kitchen; the household's rules over the home's devices). What decides when she speaks, takes the floor, keeps a
promise or brings something up herself is her personality, and is never split: it is one plugin, whole, there by default (never a part of it in a plugin
of some other skill). A plugin
that would only switch a behaviour of hers on is a setting, and her settings and her mood are where that lives.

A plugin brings no charter, no role, no premises, no principals, no list of other plugins she may use. Installing,
turning on, turning off or uninstalling one takes effect while she runs, with no restart: a package is loaded beside
her; an image is taken by loading her rules again.

**Three images, each on the one before.** Her core's golden moves for none of this.

| image | members | certified in | runs when |
|---|---|---|---|
| her core (`persona`) | timers, music, habits, temperament, escalate | nina-narratives `workspaces/persona` | always: what the others are built on |
| her personality (`personality`) | her core, and Book II: situations, commitments, attention, social, curiosity, self_model, persona | nina-narratives `workspaces/personality` (built 2026-12-19: v-5f781c394ca2; her core's five members linked, her cognition's seven, the planner attention, no home in it), shipped by the `personality` plugin | by default: the plugin ships in her release, as her own persona plugin does (nina-live `packaging/tree.sh`), and a newer one is taken from the marketplace |
| the household's | her personality, and devices, air, comfort, scenes, agenda, glow, routines, told: how she behaves with a home's devices | today's `office` image, already certified (nina-office-worker `domains`): the same twenty members | household is installed |

**Home and household.** The home is what there is: rooms and devices, found by the device plugins (Home Assistant,
Tuya, Prana, a sensor), which are mechanical. The household is how she behaves with them: the rules for a light, the
ventilation, a room's comfort, the scenes, the routines of the day. A device plugin without household gives her
devices she sees and does nothing with; so a device plugin asks for household in the marketplace, and installing one
brings it.

Each contains the one above it (a composition has no inheritance: a wider image holds copies of the narrower one's
members), so a fix to her core moves all three, a fix to her personality moves two, a fix to the household's rules
moves one, and none but the first moves her core's golden. The thirteen-member image of today (her core and the
household's members, no cognition: nina-narratives `devices`) stays certified for the source builds and the tests
that use it, and is no release's. Mail and documents at home, a thermostat in an office: every installed plugin's
tools are hers with whichever image runs. What is installed decides which image runs, the widest; no role, no config
line. **The limit, until the runtime's work is done:** two images of which neither contains the other (the
household's, and a car's two-seat dialogue) cannot run together; the second is refused at install, with that reason on
her Plugins card. A package of several members reading her own world (the runtime's work, revisor's) removes the
limit and the copies; then the household's rules become a package beside her and combine freely with another's. Her
personality stays an image: her planner is in it (attention), and a planner is not run beside her.

**Her place is what her devices say.** Rooms and devices come from whichever device providers are installed (Home
Assistant, Tuya, Prana), each discovering what it reaches. With none installed there is no map, and she is no less
herself. A thermostat in an office and a document at home are the same skills in different rooms.

**The person speaking is the authority.** A held deed's question is answered by whoever answers it, on her card or
in words; that answer counts. There are no principals, no standings, no administrator or owner whose yes alone counts,
and no "owner's phone is near". The security ontology with roles stays in the catalogue, undeployed, until her voice
can tell one person from another.

**Her day is hers.** Quiet hours are her setting, the same wherever she runs. Her moods are hers. The household adds
its routines (sleep and wake) as data. Greeting somebody who comes in, and small talk, are hers: how much she engages
is her mood's and her settings', and no plugin switches it on. (Today it is off everywhere but in an office, by two
timers the office's day sets, and her mood has no say: making her mood decide is new work, phase 2 where it is her
setting, phase 5 where it is her temperament's rules.) She escalates on whatever channel she has (a messaging plugin
installed).

**Safety stays in her rules.** Every installed plugin's tools are hers. What keeps a deed safe is what already judges
it: her consent rules over the deed and its class, whoever asks, and the plugin's own refusals. No plugin is kept from
starting, and no tool is kept from her, by a place.

## What is cut

| The old model's part | Where it went |
|---|---|
| `binds:` in a plugin's manifest (premises, role, called, charter, map, fallback_map, principals, moods, escalate, tasks) | removed from every plugin and from the manifest reader. What a skill still brings moves to a `skill:` block: `composition` (its image, until packages of several members), and the household's `day` (its routines) and `initiative` |
| Choosing a binding at her start by her config's `role:`; "several plugins bind her, none chosen"; a restart to take a place | removed: nothing binds. The widest installed image runs, taken while she runs; two that do not contain each other: the second refused at install |
| A director image per premises (office-worker's 30 domains, several byte-identical copies of hers) | an image per layer, not per place (three images, above). The copies go with the runtime's packages of several members |
| Role and charter fragments (house.md, office.md; "housekeeper", "community organizer", "communication assistant") | removed: one charter, hers |
| The office's director overlay (`office_director`) | the household's director (`household_director`, 2026-12-19) until that image becomes packages; then a package proposes deeds only in its own field |
| The premises map (a house by discovery, the studio's fixed map) | her device providers' discovery; a fixed map only as a test's world |
| Principals and standing; "only the administrator's yes counts"; the owner near | removed: the person speaking answers |
| Day, initiative and moods per premises | quiet hours: her setting. Moods: hers. A skill's own occasions and what it may bring up in its own field: its data (`day`, `initiative`), read whichever other skills are installed |
| `tasks: {plugins, refuse}` and the premises' gate on plugins and tools | removed: every installed plugin's tools are hers; her consent rules judge deeds |
| Her config's `role:` and the harness's `PREMISES=` | removed |
| Certifying a premises image | each image certified by its owner: her core's in nina-narratives (`sitl/certify.sh`), her personality's and the household's in their plugins (`certify.sh`). What changes: nothing in them names a premises or a role |

## The plugins after the cut

| plugin | after |
|---|---|
| home-assistant, tuya, prana | unchanged: device providers, the home's skills |
| office-worker | **becomes the `personality` plugin**: Book II whole, its own certified image apart from her core's, shipped with her by default and upgraded from the marketplace. Its role, charter, principals, arrivals timers and plugin gate removed; its name `personality` (the maintainer's), its marketplace line saying what it is. It cannot be uninstalled, only upgraded: she has one personality |
| household | **kept: how she behaves with a home's devices.** The marketplace entry that brings the household's image (the twenty members: her personality and the household's rules). Its rules: the ventilation, a room's comfort and the scenes in the plugin (`domains/`, from nina-ha-plugin on 2026-12-19: nina-household-plugin 402c23d, the images unchanged), beside the home's interface; lights, routines, glow and what she was told still in nina-narratives `devices`, all certified into that one image. Their ports are written in Home Assistant's tree of device kinds (her ontology's `port/ha.llp`): a port over any provider's units is work to come. Besides its rules the plugin holds: the home's interface and map slots (linked into the image when it is built; they stay where they are), its day (the routines at sleep and wake, the reminder occasions) and its initiative (read by no code yet). Its role, charter and principals removed; moods.yaml removed (her moods are hers: nina-live `catalog/character.yaml`, her temperament's); its quiet hours become her setting. **Not so today, the first work of phase 2:** installing it does not bring the home's image; her config's catalog decides (a source build has the home's image, a release has hers) |
| the others | unchanged |

## The work

From a sweep of every repository (2026-12-19). Each phase lands on main with its tests; her start stops reading
`binds:` only once no plugin needs it, so nothing ships half-cut. Phases 1 to 4 move no golden: they change nina-live,
the plugins' manifests and data, the tests and the documents. What moves a golden is gathered in phase 5, done at a
planned recertification (nina-controller's).

### Where it stands (2026-12-19)

Landed on main, each with its tests:

- **Authority** (phase 1): nina-live e108031. The person speaking answers.
- **Which image runs** (phase 2): nina-live 29efca2, 12bffed. Of the installed plugins that bring a composition, the
  one whose members contain every other's; nothing in her config chooses (`role:` is no longer read, said once in
  her log). A plugin's `skill: {composition, day}` is read; `binds:` is read as the same thing until no plugin has
  one. The gate on other plugins and their tools is gone, and with it "its rules take effect at her next start".
  Her store takes the widest image by herself on install, on, off and uninstall.
- **The household's image** (phase 3): nina-household-plugin afca123, `image/`, from nina-office-worker byte for
  byte (v-3e491305c18f), with its chapter fixtures and its certification; `skill:` in its plugin.yaml (0.3.0).
- **The `personality` plugin** (phase 3): nina-personality-plugin (the nina-office-worker repository, renamed on 2026-12-19; GitHub sends the old address on), 0.6.0. Its image
  is `workspaces/personality` built where it ships: v-1fa01df01646 there, v-5f781c394ca2 here, the same rules
  (every member's compiled program is the same; the five core members' source keys take in where a file was read
  from).
- **The harness**: `office.sh` writes no `role:`; its office fixture is the last office-worker's own files over the
  household's image; `SKILLS="personality household"` lists the new plugins as they ship. Run so on a
  release-shaped config: with both, "her rules: household's image", and a typed "Turn on the studio light" went
  through its devices card to the provider; with personality alone, a timer was set by its timers card.
- **Greeting is her own setting** (phase 2): nina-live e3f7eea, nina-kiosk ac1cac7. A switch on her Settings card,
  off until turned on. Turned on, her mood decides how far she goes: its sociability against her temperament
  file's thresholds (`catalog/persona.yaml` `engage:`): a greeting in every mood but sleep, one remark to somebody
  who stays in the sociable ones (wake, lively, cozy, playful). The lengths of time are that file's. The
  personality plugin has no day file (nina-personality-plugin 728aa43). An older plugin's `arrivals` still turns it on
  when the switch was never touched (the harness's office fixture).

Three things are not as the plan below says, each for a reason:

1. **Taking an image is still a start of her process.** She does it by herself a few seconds after the store
   changes, so nobody restarts her; an image taken inside the running process needs her core's home opened again in
   place, which is work to come.
2. **Two images of which neither contains the other**: the second is not refused at install. The larger runs and
   her Plugins card says which, and how to run the other (turn the first off). Refusing an install for what another
   plugin holds would leave the person unable to try it.
3. **The household keeps `binds:`, its charter and its principals** beside `skill:`, read only by a nina-core from
   before `skill:` (0.7 and older), which would otherwise lose its home's map and day on upgrading the plugin
   alone. They go when no such core is in use. Its moods.yaml stays as data: what a mood means for a home's devices
   is the household's, the moods are hers.

A fact found on the way: **a released Nina has only her core's five members.** A source build's catalog is the
home's thirteen (the house on Pascal runs that), so the home's device rules, what she was told, her routines and
her agenda card reached a released Nina only through the office's image. They are the household's now: installing
it brings them.

Her personality's members and the same members inside the household's image are not the same files: with no home
in the image her own five are the place's variants (`workspaces/persona`), in the household's they are the home's
(`devices/`), and the cognition's entry files differ in a few studio words (the office's fixtures). One source for
both comes with phase 5.

- **Her charter is hers** (phase 2): nina-live 97d2ca7. A plugin with `skill:` brings no charter, so her own slots
  (`prompts/premises.md`) are her charter wherever she is; their cards name every card a skill may give her
  (devices, air, comfort, scenes, glow, timers, agenda, routines, told, music, habits) and her start leaves out those
  she was not given. The slots (`{{premises.*}}`) stay as the way an older plugin's charter fills them.
- **Her personality ships with her** (phase 3): nina-live 3eb8c61. The release tree carries the plugin at
  `PIN_PERSONALITY` in `/opt/nina/plugins/personality`, and the package's config lists it `shipped: true`: a later
  version installed from her marketplace runs in its place (she starts again with it), uninstalling it brings hers
  back, and the plugin itself cannot be uninstalled (Off on her Plugins card leaves her own five). tree.sh refuses a
  personality image of another ontology than her core image's. An account from an older package keeps its
  nina.yaml, so it gets the plugin only from the marketplace.
- **A device plugin brings household** (phase 3): nina-live 78ed323. A marketplace entry's `brings:` names the
  plugins an install brings along; her store installs each from the same marketplace when it is not there. The
  entries get it at the release.
- **Her store and her Plugins card** (phase 3): nina-kiosk 04c1881; no "not started" of a premises', and the note
  above the list says which of two unrelated images she runs.

Still to do in phases 2 and 3: the marketplace entries, with the release (personality at nina-personality-plugin;
tuya, prana and home-assistant with `brings: [household]`; office-worker's entry retired). Until the release the
marketplace offers office-worker 0.5.0 and household 0.2.0 at their pinned commits. `DefaultAttire` still reads the
running image's name (a persona plugin with a work attire wears it by default when the household's image, named
`office`, runs); the user left the attire as it is (the person's selector), so it waits for phase 5's rename.

**Phase 1, authority (nina-live).** The person speaking answers: see "Authority" under phase 2; it comes first
because it is the smallest cut and the one every other test leans on. The rules that name an owner or an
administrator stay in the images, never reached (nobody is told to be one), until phase 5.

**Phase 2, her start (nina-live).**
- Which image runs: the widest installed (a skill's `composition`), taken while she runs; with none, hers. Installing
  the home's skills brings the home's image (today her config's catalog decides). Two images of which neither
  contains the other: the second refused at install, said on her Plugins card.
- `app/binding.go` removed (the `Binds` reader, choosing a binding, the premises' image and its certification check,
  the plugin and tool gates, `Premises`, `premisesOf`, `quietAt`, `ownMap`'s premises map); config `role:` removed.
- Her charter: `prompts/premises.md` folded into `personas/nina/persona.md` and `prompts/voice.md`; every
  `{{premises.*}}` slot and `charterSlots` removed (`{{skills}}`, a skill's charter, stays).
- Her store: `choice`, `binder`, `refuses`, `premisesRefuse`, `notStarted`, "its rules take effect at her next start"
  removed; a plugin's package loaded live as kitchen's is, a plugin's image by loading her rules again (what
  `takePlace` did for a binding, without the place).
- Authority: the person speaking answers. `Cfg.Everybody`/`Trusted`, `Administrator`, `asksAs`, `ErrNotTheirs`,
  `ConfirmOwnerNear`, the `owner_near` consent path removed (`core/told.go`, `yes.go`, `confirm.go`, `gate.go`,
  `quiet.go`, `deed.go`; taps and choices in `cardview.go`, `which.go`). metis-runtime's role plumbing is the security
  ontology's and stays.
- Her day: `Cfg.Quiet` from her settings (no premises' quiet hours); `GreetAfter`/`SmallTalkAfter` become her own
  settings (her Settings card), no longer the office day's `arrivals`; her mood scales them. Their default is off, as at home
  today, until the person turns them on.
- A persona's attire: the person's choice in her settings' selector, unchanged. `DefaultAttire` loses its premises
  argument: a persona nobody chose an attire for wears its first (one persona has attires today, Elio: weekend; in an
  office it wore work until chosen).
- `scripts/harness/office.sh`: `PREMISES=` and `role:` removed; its office world stays as a world file.
- Their tests (binding, charter, premises choice, personas' attire, plugintest, told's administrator, `ErrNotTheirs`).

**Phase 3, the plugins and her screens.**
- The `personality` plugin: its composition is nina-narratives `workspaces/personality` (her core's five members and
  Book II's seven under one director; it builds, 2026-12-19), certified with the catalog (`sitl/certify.sh`), where
  her cognition's rules are; the plugin ships the built image; packaging puts it beside her persona plugin; her
  store shows it as hers, with an upgrade and no uninstall.
- The device plugins (home-assistant, tuya, prana) ask for household in the marketplace: installing one brings it.
- nina-household-plugin and nina-office-worker kept as plugins: their `binds:` blocks become `skill:` blocks
  (composition; the household's day and initiative); their charters, principals, moods and role words removed; their
  entries' lines say what they are, not premises (office-worker's "The studio's communication assistant",
  home-assistant's "the home the Household plugin binds"). The household's image (today's `office` image, in
  nina-office-worker) moves to nina-household-plugin, byte for byte, so its golden stays.
- The five persona plugins: their `{{premises.*}}` slots removed.
- nina-kiosk: "not started by her premises" and the premises choice note removed from her Plugins card (and their two
  unit tests).

**Phase 4, the tests and the documents.**
- nina-testing: release-check's premises stages become one Nina with every plugin; S5d's administrator cases
  retired; the household sunny test stays, the office-worker one becomes her personality's (a promise kept, a
  reminder for somebody), mail at home is google-services' test, and their lifecycle check loses its restart.
- Documents: nina-live README, packaging notes, `docs/design/channels.md`, `near-phone.md`; nina-narratives README,
  `docs/ARCHITECTURE.md`, `SECURITY.md`, `CONSENT.md`, `RUNTIME.md`, `SKILLS-AND-PROVIDERS.md`, `OFFICE-SENSING.md`;
  the Nina skill guides (`role/`, `release/`, `persona-testing/`, `plugin-writing/`, `sitl-catalog/`, `SKILL.md`: "home
  and office companion").

**Phase 5, at a planned recertification (the goldens move; nina-controller certifies).**
- Done early (2026-12-19, the user: "clean up the naming"; nina-household-plugin ed32550): the household's
  twenty-member image is named `household`, its director `household_director`. Its golden moved; her core's did not.
- The deployed rules lose whose-yes-counts: `office_consent`, `consent_office(_idea)`, `by_owner_near`, `not_theirs`,
  the "I am the administrator" intent (`devices/told`). The security ontology's roles (agency `owner member guest`,
  `free`, `may`, `barred`) stay in the catalogue, undeployed, until her voice tells people apart.
- `place_mode`/`place_mood` "supplied by the active premises" become hers.
- With the runtime's packages of several members: the household's rules become a package beside her; the copies,
  `household_director`, and nina-narratives' `workspaces/office` and `workspaces/home` images go.
