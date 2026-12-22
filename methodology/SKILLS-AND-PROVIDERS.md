# Skills and providers: Nina keeps the skill, a plugin provides it

**Design (the maintainer, 2026-12-04; written by nina-controller, cross-checked against nina-live main).**

## The rule

A **skill** is Nina's: an abstract interface, its rules (a Metis domain whose deeds are in the ontology), her
tools, and her card. A **provider** is a plugin that backs one or more skills with a concrete service. The
provider brings its connection, its settings card and its transport. The card a person uses belongs to the skill,
whoever backs it.

This is how Home Assistant already works for her: Home Assistant draws the home's dashboards and runs automations,
and Nina reaches it only through MCP and her rules. No provider is expected to provide every card its service
could offer: Google's tooling is wide, and drawing a card for each of its services would make no sense. A skill
takes the few operations it needs and maps them onto the provider in use, Google today, another one later.

| | Nina's (the skill) | The provider's (the plugin) |
|---|---|---|
| Interface | the operations, in her terms (a Go port in nina-live) | an adapter: its MCP tools mapped onto the port |
| Rules | the domain, its deeds in the ontology, consent | nothing: a plugin never decides |
| Writes | proposed to Metis ([the plugin-writing skill's writes](https://github.com/nina-ai-dev/nina-live/blob/main/skills/nina/plugin-writing/GUIDE.md#4a-the-adapter-the-tools-of-its-module)) | carried out only when a decision is bound to them, with a receipt |
| Cards | the skill's card (show, browse, act) | its settings card (sign-in, account, link) and, when a service needs one, an embedded player the skill's card loads |
| Several providers | one skill, merged views (HA's lists and Google's lists in one agenda) | each declares what it provides |

A plugin declares what it provides in `plugin.yaml`. It replaces today's roles (`media:`, `channel:`, `home:`)
and the linked bindings:

```yaml
provides:
  agenda:    {calendars: true, lists: true}        # agenda.Backend over google_calendar_*, google_task_*
  media:     {photos: [albums, pick], videos: [search, playlists]}
  mail:      {read: true, draft: true, send: false}
  documents: {search: true}                       # google_search (Gmail, Drive, Calendar, Chat at once)
```

The mapping from the port's operations to the plugin's MCP tools lives in its bridge, next to the entity model
(`ontology.yaml`'s `callbacks:` already records each tool's operation and receipt). The capability records
(proposal service step 1) are generated from it.

## Nina's skills

Cross-checked against nina-live: an existing port is named; "new" means no port exists yet.

| Skill | What she does | Port | Providers now | Later |
|---|---|---|---|---|
| **Agenda** | calendars, lists, to-dos: read, add, remove | `agenda.Backend` + `plugin.Reader` | Home Assistant, Google | CalDAV, Microsoft |
| **Media and memories** | albums, photos, videos: show, browse, pick into her album, her playlists; keep the household's photos as records | `plugin.Photos`, `plugin.Videos`, `Wiring.Albums` | Google Photos, YouTube | Immich, a NAS folder, Jellyfin |
| **Music** | radio, play, stop, louder | `music.Backend` | radio-browser, Home Assistant players, the tablet's player | Spotify |
| **Mail** (new) | search, read, summarize, draft; send with consent | new `mail` port | Google (Gmail MCP: search, read, draft) | IMAP/SMTP, Microsoft |
| **Messaging** | conversations and groups shown (her chat card); sending on a person's request, a lasting deed with consent | `plugin.Channel` (transport) + a new send port | WhatsApp (communication) | Signal, Telegram, SMS, Google Chat |
| **Readings** | the room's temperature, humidity, a sensor's battery: answered, and shown on a small card | world lines (`Wiring.Lines`) | Tuya, Home Assistant sensors | Zigbee, any MCP sensor |
| **Weather** | forecast, the meteogram | `weather.Source` | Met.no (direct) | |
| **Search and research** | the web, her documents | `websearch`; `google_search` | SearxNG, Google (Gmail, Drive, Calendar, Chat) | |
| **Timers, habits, escalation, temperament, explain** | her own, no provider | in-process | | |

## Skills to add (each a port first; providers can come later)

| Skill | Why she needs it | Provider candidates |
|---|---|---|
| **People** | "send it to Ana", "invite the office": a person's name to an address on a transport (mail, WhatsApp). Mail and Messaging are unsafe without it: today the model guesses the address | Google Contacts (People API), WhatsApp contacts, the office's members (Office Worker) |
| **Documents and notes** | "keep this", "what did we decide about the boiler?": records she writes and finds again, beyond her own memory | Google Drive and Docs, a local folder |
| **Places and travel** | "when should I leave for the dentist?": travel time to an agenda event | Google Maps (no MCP yet), OpenStreetMap routing |
| **Notifications** | reaching a person who isn't near her (escalation, a timer for someone out): one port, several transports | WhatsApp, push (ntfy), mail |
| **Shopping** (later) | the shopping list to an order | none yet |

## What changes in the plugin relocation (s-f32b2adb)

claudia's assessment stands for the code (A, B, C). The cards follow the skill, not the provider:

| Card | claudia's brief | Now |
|---|---|---|
| Photos (slideshow, albums) | to Google | **stays Nina's** (Media and memories) |
| Photo picker | to Google | the skill's card shows it; Google provides the picking session (`Photos.NewPicking`) |
| YouTube video card and stage player | to Google | the card and the stage are Nina's; Google's web/ ships the **player** the stage loads (an iframe player is provider-specific) |
| Chat card (messages, groups) | to Communication | **stays Nina's** (Messaging) |
| WhatsApp linking (QR, linked device, which groups) | to Communication | to Communication: its settings card |
| Google sign-in, client, revoke | to Google | to Google: its settings card |
| Agenda | into core | into core (unchanged) |
| Temperature (Tuya) | not listed | a small Readings card, Nina's; Tuya keeps only its settings card |

## Steps

1. The `provides:` block in the three plugins' manifests; nina-live reads it beside the old roles.
2. Ports fed by MCP: each port gets an adapter that calls the provider's tools, replacing the linked bindings
   (`binding/`). This unblocks nina-pocket (s-9e1be6c7) and relocation rows A4-8.
3. The cards per the table above.
4. Mail and Messaging sends through the proposal service: a lasting deed (`publish` for a message or mail, `invite`
   for an invitation) asks for consent and names the recipient and channel.
5. People: the port, and the Google Contacts provider.

Pascal keeps behaving as it does today at each step: same cards in the same places, now drawn by Nina.
