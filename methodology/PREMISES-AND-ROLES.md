# Premises and roles: Nina is not a house

**Proposal for the maintainer's review (2026-12-04).** Nina, the persona, is attached to no premises. A plugin binds
her to a place and gives her a role there:
- the Home Assistant plugin binds her to a **house**, as its housekeeper;
- the Office Worker plugin binds her to an **office**, as its community organizer (the person-facing words are
  "communication assistant").

Today she is a house by default. On the office machine, with no Home Assistant, she still proposes house tasks when
someone in the office talks to her.

## What ties her to a house today

| Layer | Where | The house assumption |
|---|---|---|
| Her charter | nina-live `prompts/nina.md` ("You are Nina, the voice of this home. You live in the house…"), `prompts/voice.md` (three roles: "the person in the home"; `HOME` lines; "the home's cards": air, lights, media, scenes, comfort; Home Assistant task tools) | Every turn starts from a house. Line 79's "guests from several communities, in at least five languages" reads like the office's |
| Her composition | nina-narratives `devices/composition.yaml` (`name: home`; capacity `shared/home_map.llp`; `iface/home.llp`; HA's lights, air, media, comfort, scenes and glow next to her own timers, music, habits, temperament and escalate) | The deployed composition is the house. The office machine runs it too (acasa `live/nina-pero.yaml` takes the main catalog; its comment says it will move "once nina-live takes its members from the workspace") |
| The premise-free core | nina-narratives `workspaces/persona` (timers, music, habits, temperament, escalate: what Docker ships) | Still uses the house's capacity (`shared/home_map.llp`) and interface (`iface/home.llp`) |
| Her world | nina-live `{{home}}` (`homeLine` from the home map), the semantic world's `home` adapter, `HOME` lines | One map, a house's rooms |
| Her routines | timers' reminders "for leaving, bedtime, coming back"; habits; quiet hours after 22:00 | A household's day |
| Who asks | origin, not role; "everybody asks as the owner" (the decision of 2026-12-01, until a security ontology) | A household with one owner. An office has many people who come and go |
| Book II | nina-narratives `workspaces/office` (seven cognition specialists, `office_director`, the studio map, twelve chapter fixtures) | Encoded and checked, but **never deployed**: it isn't a plugin, and no machine runs it |

## The model

**The persona is the core.** Her character, temperament, timers, music, habits, escalation, memory and continuity
belong to her wherever she is. Her composition is `workspaces/persona`, with no premises.

**A premises plugin binds her.** It is a plugin that declares `binds:` in its `plugin.yaml`. It carries:

| Override | What the plugin brings | House (HA plugin) | Office (Office Worker plugin) |
|---|---|---|---|
| **1. Role and charter** | A charter fragment appended to her core charter: who she is here, what she cares about, what she never offers | Housekeeper: the house's comfort, devices, routines | Community organizer: the people who come and go, introductions, the shared calendar, follow-ups, events; **never device or house tasks** |
| **2. Members** | The specialists joining her composition (certified, as the plugin's own image beside hers through `ontolink`) | lights, air, media, comfort, scenes, glow | situations, commitments, attention, social, curiosity, self_model, and the office's persona unit |
| **3. Director overlay** | Which deeds may be proposed unprompted, the planner, the routing | the house's director routing (today's `director`) | `office_director` (reminder proposals, research offers, utterance receipts) |
| **4. Premises map** | Rooms and places for `{{premises}}` (today `{{home}}`) and the world | HA discovery's map | `world/office.map.json` (the studio) |
| **5. Principals** | Who asks, and with what standing | the household: an owner, family, guests | the community: members, visitors, the office manager. A visitor's request isn't an owner's (until the security ontology: the default is consent, and no deed on someone else's things) |
| **6. Day and quiet hours** | Routines, reminder kinds, quiet hours | leaving, bedtime, coming back; quiet after 22:00 | arrivals, meetings, lunch, end of day; quiet outside opening hours |
| **7. Initiative** | What she may bring up herself (NOTE turns) | air, temperature, devices left on | who's new, a pending introduction, today's events, an unanswered request |
| **8. Escalation** | Who she turns to | the household (WhatsApp) | the office manager or the community channel (Communicator) |
| **9. Task tools** | Which plugin tools her tasks see in this role (through the per-run tools hook, `tasks.Catalog`) | Home Assistant's reads | Google (the office account), Communicator; no Home Assistant |

**Sensors aren't premises.** Tuya (`kind: endpoints`, no rules) gives readings. Each reading is bound to a room of
the **active** premises map (the office's kitchen and office room). On the office machine she can answer "how warm is
the kitchen?" without being a housekeeper.

**One premises per deployment in this release.** The machine's config names its role (`role: office` or
`role: house`). The installed plugin with that `binds:` is the active binding, and another premises plugin, if
installed, stays dormant. A Nina bound to two places at once (a pocket Nina moving between home and office) comes
later. It needs per-premises memory and the director to know where she is.

### `plugin.yaml` sketch

```yaml
name: office-worker
kind: knowledge                  # rules only: no process, no tools
binds:
  premises: office
  role: community-organizer      # the person-facing word: "communication assistant"
  charter: charter/office.md     # appended to her core charter
  composition: domains/composition.yaml   # its members, capacity, interface and director (certified image)
  map: world/office.map.json
  principals: principals.yaml    # community, visitors, manager
  day: day.yaml                  # routines, reminder kinds, quiet hours
  initiative: initiative.yaml    # what she may bring up
  escalate: {channel: communication}
  tasks: {plugins: [google-services, communication]}
fixtures: scenarios/             # Book II's twelve chapter fixtures: the plugin's certification
```

The Home Assistant plugin gets the same `binds:` block for the house, moved out of her core charter and the
composition.

## Work

| # | What | Who | Where |
|---|---|---|---|
| 1 | **Office Worker plugin.** `workspaces/office` becomes the `nina-office-worker` repo: the manifest above, the office charter (from Book II), principals, day, initiative; its composition built and certified as its own image; the twelve fixtures green | Codex (rules and prototypes) | new repo, plus the marketplace (`nina-plugins`) |
| 2 | **A premise-free core.** `workspaces/persona` without `home_map`/`iface/home`: a generic place capacity and interface that a premises plugin fills. The house's capacity and interface move into the HA plugin | Codex | nina-narratives, nina-ha-plugin |
| 3 | **The charter split.** `prompts/nina.md` and `voice.md` become the core (no house); the house parts move into the HA plugin's `charter/house.md`; `{{home}}` becomes `{{premises}}`, and `HOME` lines become `PLACE` (or keep the label and change its meaning) | claudia | nina-live, nina-ha-plugin |
| 4 | **Binding in nina-live.** Read `binds:`; the role from config; assemble her charter, composition (core plus the plugin's certified image through `ontolink`), map, principals, day, initiative, escalation and the task catalog from the active binding; a rules-only (`kind: knowledge`) plugin loaded with no process | claudia | nina-live |
| 5 | **Tuya readings bound to rooms** of the active map | claudia | nina-live, tuya |
| 6 | **The office machine:** `role: office`, the Office Worker plugin installed, Home Assistant not installed; a silent check that she offers office work and never house tasks, and answers the kitchen's temperature | claudia | acasa `live/nina-pero.yaml`, the office machine |

Status (2026-12-05): 2 is on main (nina-narratives d5b7b53, nina-ha-plugin b108b7f; certified: the persona image
a95a0a5d5b89, every other image unchanged, 37 scenarios the same). Follow-up: the persona's timers, music, habits and
temperament are copies of devices/' members with `: home` read as `: place`. When the house provides the place
interface, devices/ links them again, so one copy of each rule remains.

Order: 1 and 2 (Codex) in parallel with 3 and 4 (claudia); then 5 and 6. Pascal keeps `role: house` throughout, and
must behave exactly as today.

## Decisions for the maintainer

1. Approve the model: the persona as a premise-free core, and premises plugins (`binds:`) giving her a role, one per
   deployment for now.
2. The office role's words: "community organizer" in her own rules and charter, and "communication assistant" to people.
3. A visitor in the office asks with less standing than the owner. This is the first step away from "everybody asks
   as the owner" (2026-12-01), scoped to the office.
