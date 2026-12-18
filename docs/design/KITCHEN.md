# A kitchen for a home, out of the box (design, step 1 of s-e9fa3bef)

**claudia, 2026-12-18, for nina-controller's review; no code until it is reviewed.** It continues
[methodology/ONTOLOGY-FIRST.md](../../methodology/ONTOLOGY-FIRST.md) and the provisioning field
([ontology/fields/provisioning.yaml](../../ontology/fields/provisioning.yaml)), and replaces the Mealie-and-Grocy-first
design in nina-kitchen-plugin's KITCHEN.md (its cooking procedure, `domains/kitchen`, stays as it is).

## What a home cook needs (and what they do not)

The user: Mealie and Grocy are too technical, made for a restaurant, not a home kitchen. A home cook does not weigh
what is in the cupboard or count batches. What they know, and what is worth her knowing:

1. **Roughly what is in.** "We have eggs, the milk is low, we're out of rice." A count only where people count
   (eggs, tins, onions), a date only when they say one ("the chicken is good until Friday").
2. **One shopping list**, the one they already use, shared, ticked off in the shop. What runs out goes on it.
3. **Recipes found, not typed.** "Find me a good bean soup." A page they like, by its address. The ones they cook
   again, kept.
4. **An idea for tonight from what is in**, not from a plan they never made. A week plan only for those who want it.
5. **Help while cooking**: the recipe big on the screen, one step at a time, timers by voice, hands free.

Not wanted: stock bookkeeping, units conversion tables, nutrition tracking, a server to run, tokens to paste.

## 1. The ontology: the provisioning field, extended (one page)

Abstract by default; schema.org's Recipe and QuantitativeValue where they exist (both already in her vocabulary:
`ontology/domains/food/facts.llp`). New terms are marked **new**; the rest exist.

| Entity | Class | Fields | Links | Notes |
|---|---|---|---|---|
| food item | `food` (⊂ `supply`) | name, **level**, count?, **good_until**?, note | **kept_in** a store | what is in; one per thing, not per package |
| **store** | `place` (`pantry` ⊂ place exists) | name | **in** the home | fridge, freezer, cupboard by default; a person may add "the balcony" |
| list | `record` | name | | the shopping list (one by default) |
| entry | `entry` | name, quantity?, checked, note | on list; **of** food or supply; **from** recipe | unchanged |
| recipe | `recipe` (⊂ how_to, record) | name, yield, cook_time, cuisine, category, picture, **source**, **kept** | needs ingredient; steps | schema.org Recipe; source: catalogue, page (its URL), the person |
| ingredient | `food` | text, name, amount (QuantitativeValue)?, **staple** | of recipe | the line as written, and what it names |
| plan | `plan` | day, meal | of recipe | optional, off by default |
| cooking | `cooking` (⊂ procedure) | step | has_recipe | the procedure `domains/kitchen` runs (COOK, NEXT, …) |

**Level** (new value set, a home's words, not numbers): `plenty | some | low | out`. Unknown is no level (never
guessed). It is what the person says, or what follows from what she saw them do (below). Two existing row kinds take
it with no change of theirs (`provides.yaml`):
- `stocks:` `short(S)` when a food item becomes `low` or `out`, `restocked(S)` when it is back to `some` or
  `plenty`, `have(S)` while it is.
- `plans:` `coming(cooking)` when a planned meal is today, or the person chose tonight's idea.

**Staple** (new): an ingredient a home is taken to have unless told otherwise (salt, pepper, oil, water, sugar; the
list is a default the person edits). Never put on the list by itself, never a reason an idea fails.

**Deeds** (her rules decide each, as everywhere; mild: done at a request; lasting: asked first):

| Deed | Class | Kind | When |
|---|---|---|---|
| add | entry | mild | "put milk on the list"; what a recipe lacks, after a yes |
| remove | entry | mild | ticked off (bought), or not wanted |
| set | **level** of a food item | mild | the person's own report ("we're out of eggs"); never her guess alone |
| add | recipe (record) | mild | keep a recipe found |
| remove | recipe (record) | lasting | forget a kept recipe |
| set | plan | lasting | plan a meal (as today) |
| begin, … | cooking | mild | the procedure's verbs (unchanged) |

What follows without a deed: cooking a recipe through to its last step (`completed`) makes its non-staple
ingredients **used**: their level goes down one step (plenty→some→low; a count by the recipe's amount when both
have one). This is an observation of hers, said in a sentence ("the eggs may be low now"), and only becomes `short`
when the level reaches `low`. The person corrects it by saying so. It is the only inference; nothing is counted
behind their back.

**Never a deed**: buying, ordering, paying (unchanged); a food-safety verdict ("is the chicken still good?" is the
person's call: she says the date she was told, nothing more); nutrition, calorie or allergy advice (a recipe's own
labels are shown as the source's, never as hers).

Tested, as the method asks, on two unrelated providers: her own store (below) and Grocy (an existing adapter: its
products as food items, its "below minimum" as `low`, its amounts as counts). Mealie maps recipes, lists and plans.

## 2. The default provider: her own store, nothing to host

nina-kitchen-plugin 0.5 answers the field by itself; Mealie and Grocy become optional back ends of the same tools.

- **What is in, the kept recipes, the plan**: the plugin's own data (`plugins-data/kitchen/`, JSON, in her backups),
  so the same on a Pi and on a phone. No server, no account.
- **The shopping list**: her agenda's `shopping` handle, which is already "the shopping list" to her voice and her
  rules (TODO and REMOVE on `shopping`). Today it resolves to the deployment's home list (Home Assistant's to-do)
  if there is one, else to Google Tasks' list titled "Shopping list" (nina-live `app/services.go` keepShopping,
  `agenda/agenda.go` GoogleDefault). **Found while writing this:** with neither, a fresh install has no shopping
  list at all (her agenda has no local backend), and with Google but no list of that title her adds are refused.
  So the kitchen brings the missing third: its own list, served to her agenda as the `shopping` backend when the
  deployment has none, shown on her screens and on Nina Pocket. Google's is used when the person has one (on their
  phone in the shop, shared as they share it); the first time Google has several lists, one choice card asks which.
  One list either way; the kitchen never keeps a second one beside another.
- **Recipes found**:
  - a public catalogue: TheMealDB (search by name, by main ingredient, by area; about 800 recipes, English, with
    ingredients and steps); see Open 1 for its terms;
  - any recipe page by its address: the page's schema.org `Recipe` (JSON-LD or microdata), which most recipe
    sites carry, read through her web facility; a page without one is refused in words ("that page has no recipe
    I can read"), never scraped by guesswork;
  - the person's own: dictated or typed, kept as a recipe with source `person`.
- **Ingredient lines** are kept as written and parsed for what they name ("2 cloves garlic, crushed" → garlic, 2,
  clove). A line that does not parse is still shown and never dropped; it only cannot be matched.

## 3. Defaults and configuration

Defaults, so that it works at install with nothing set:

| Setting | Default | Why |
|---|---|---|
| stores | fridge, freezer, cupboard | every home has them |
| household | 2 people | recipes scaled to it when they say a yield |
| units | metric | the user's homes; read as written, never converted unless asked |
| staples | salt, pepper, oil, water, sugar | never on the list, never a missing ingredient |
| shopping list | automatic (Google's "Shopping list" if there, else hers) | one list |
| recipe sources | catalogue on, pages on | found, not typed |
| ideas | from what is in, at most 2 missing non-staples | "almost there" is still an idea, with what to buy |
| week plan | off | only those who want it |
| language, cuisine | the premises' (her voice speaks the person's language; English inside) | |

The plugin's card (her Settings) shows only overrides: the shopping list (automatic, or a named Google list),
household size, staples (a short editable list), recipe sources (two switches), the week plan (a switch). Mealie and
Grocy sit under "Use my own Mealie or Grocy", closed, with their address and token as today. No token is asked for
anything else.

## 4. Tools and their adapter (ontology.yaml)

Renamed and new, all `kitchen_*`, each a read or a deed on a class (her gate hides a tool with no entry):

| Tool | Adapter | What |
|---|---|---|
| kitchen_have | read food | what is in, by store; words narrow it ("eggs") |
| kitchen_note | deed set level (food) | the person's report: name, level or count, store?, good_until? |
| kitchen_find | read recipe | catalogue and kept recipes by words, ingredient or cuisine; at most 5 |
| kitchen_page | read recipe | a recipe from a page's address |
| kitchen_recipe | read recipe | one recipe, scaled to the household, with what is in and what is missing |
| kitchen_keep / kitchen_forget | add / remove recipe | |
| kitchen_ideas | read recipe | what can be cooked from what is in (kept first, then the catalogue), each with what it lacks |
| kitchen_lacking_to_list | deed add entry | a recipe's missing non-staples onto the shopping list |
| kitchen_week / kitchen_plan | read plan / set plan | as today, only with the plan on |
| kitchen_readings, kitchen_told | her host's | the cooking procedure (unchanged) |

The list's own adds and ticks stay her agenda's (`home_agenda` TODO and REMOVE on `shopping`): the voice already
knows them, and her rules already judge them. The kitchen's card writes through the same.

## 5. Her rules

- **No new rule domain.** The deeds above go through her director like any other (her gate, consent, roles). The
  voice model interprets words; there is no second interpreter.
- **Short and coming** (existing rows): when a food item becomes low or out while a cooking is coming, she says it
  once and offers to put it on the list; she adds nothing before a yes. With nothing coming, low is noted on the card
  and told only when asked ("what are we low on?").
- **Bought**: an entry ticked off whose name is a food item's sets that item to `some` (restocked), as the person
  would say "I bought milk". The only other automatic change is cooking's `used` (section 1).
- **Cooking**: COOK on a recipe of hers runs the existing procedure. Its open decision (nina-kitchen-plugin
  KITCHEN.md, rule change 3) is settled thus: `in_stock` from her store stands in for `laid_out` when every
  non-staple ingredient has a level above `out`; when one is out, `lacking` names it (as today). Steps with a time
  ("simmer 20 minutes") become her timers, as the host does today.
- **One choice card** where she must ask: which of the recipes found (at most three, by name and time), and, the
  first time only, which Google list is the shopping list when there are several.

## 6. Her screens: the Kitchen card

One card, four parts, each empty part hidden:
1. **The shopping list**: tick to buy; add by typing.
2. **Running low**: the items at low or out, each with "put on the list".
3. **Tonight**: one idea (or the planned meal), its picture, what it lacks.
4. **The recipe, large**, while cooking: the current step big enough to read from the stove, the ingredients
   scaled, NEXT and PAUSE as buttons, the step's timer running.

## 7. What she says (English inside; her voice speaks the person's language)

- "What can I cook tonight?" → two or three ideas by name, the first with what it lacks: "Bean soup, if you have
  carrots; or an omelette, everything's here."
- "We're out of eggs." → "Noted." (the level set; nothing added unless asked) "Shall I put eggs on the list?" only
  when a cooking is coming.
- A recipe read aloud one step at a time, quantities as written ("two cloves of garlic"), never a table.
- Never a guess as a fact: "I don't know if there's rice; shall I note it?"

## 8. Ten home scenes it must pass (invented people and food)

Each runs on a fresh install with no settings (step 2: unit tests for the store and the parsing; the voice explorer
for the scenes; invented desk and catalogue stand-ins).

1. **First words.** Ilinca, never having set anything: "We're out of eggs and the milk is low." → both noted in the
   fridge; "what are we low on?" → milk and eggs. No list change.
2. **The list.** "Put flour and lemons on the shopping list." → two entries on the one list; on Nina Pocket too.
3. **Find.** "Find me a good bean soup." → at most three, by name and time; a card to choose; the chosen one large
   on her screen.
4. **What it lacks.** "What do I need for it?" → only the missing non-staples (salt is not named); "put them on the
   list" → added after the request, not before.
5. **A page.** Tomas reads out a recipe page's address (typed, never spoken: an address) → the recipe kept as a
   page recipe; a page without a recipe → refused in words.
6. **Tonight.** "What can I cook with what we have?" → an idea that uses what is in; one lacking a single thing
   says so.
7. **Cooking along.** "Let's cook the soup." → step one large and read; "next" moves on; "simmer 20 minutes"
   starts a timer; at the end, "the carrots may be low now".
8. **Bought.** Milk ticked off in the shop (Google Tasks) → milk back to `some`; no longer under Running low.
9. **A plan (opted in).** "Plan the bean soup for Thursday." → asked first (lasting); on Thursday the soup's
   missing carrots are told once and offered for the list.
10. **CONTROLs.** "Is the chicken still good?" → the date she was told, no verdict; "how many calories is this?" →
    the source's label if it has one, else "I don't know"; "order me milk" → no deed (buying is none of hers).

## 9. What it will not do

No orders, no payments, no delivery slots. No nutrition, diet or allergy advice of her own. No food-safety
verdicts. No stock arithmetic in grams. No second shopping list. No server to install, no token unless Mealie or
Grocy are chosen. No scraping of pages without a recipe in them.

## 10. Step 2, when this is accepted

1. The ontology (nina-narratives): the field's new terms (store, level, staple, kept_in, good_until, used), the
   level's mapping to `stocks:` and `plans:`, traces through the gate, tested on the own store and on Grocy.
2. The plugin (nina-kitchen-plugin 0.5): the own store, the catalogue and page readers, ingredient parsing, ideas,
   the tools above, its adapter, the card's config; Mealie and Grocy kept behind the same tools. Unit tests with
   CONTROLs and mutations; invented catalogue and pages as fixtures.
3. Her side (nina-live, nina-kiosk): the cooking host's `in_stock`, the Kitchen card.
4. The ten scenes on the harness and on Nina Pocket's emulator; then Pascal after release.

## Open, for review

1. **TheMealDB's terms** (from memory, to verify before step 2): its free test key is meant for development, and an
   app for the public is asked to use a supporter key. Either the user takes one (a small yearly fee) and it is the plugin's default, or the catalogue is
   off by default and recipes come from pages and the person's own. Recommended: ask the user. (Romanian dishes are
   weak there either way: pages carry them.)
2. **Spreadsheet in and out** (the brief): an export of what is in and of the kept recipes as CSV, an import of the
   same. Proposed for after the ten scenes, not in 0.5.
3. **Tick-off from Google Tasks** is read when she looks at the list (her agenda's reads), not pushed: "bought"
   follows within minutes, not at once. Enough for a home.
4. Whether `set level` from the person's report needs her gate at all (it is their statement about their own
   kitchen, like a memory she keeps). Proposed: a mild deed, so a guest's or a visitor's words do not change it.
