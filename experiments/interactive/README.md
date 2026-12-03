# EXPERIMENTAL: Nina's dialogue as interactive linear logic

Status: an experiment on branch `experiment/interactive-dialogue` (2026-12-03). It is not certified, not part of any
deployed composition, and not a decided design.

## The idea

Ceptre showed that linear logic generates stories, and that an **interactive stage** turns a story's pivotal moments
into choices: the enabled events become a menu, and a person picks one. Run automatically, every choice is sampled by
its weight. Run interactively, the person steers. Nina already has interaction. If her dialogue offers the person the
choices her rules generate, a conversation can go further than yes or no: longer interactive scenes, more done
together.

The ontology supplies the space of choices. It says what is, what is possible and how to do it, abstractly. When
something is amiss, it generates the ways of helping (oppose, draw, ease, shut out), and `remedy`'s `choose_remedy` is
already a weighted choice point. Making that stage interactive means **the person chooses among the ways her ontology
found**, or says "not now". Choosing is consent, over a wider solution space. Her own doubted lasting ideas become a
yes/no in the `talk` stage.

Nothing of the Ceptre ports in metis-catalog is copied here. They are under the ACSL, and this repository is
Apache-2.0. The program uses metis's own `#interactive` directive and is written from scratch.

## Files

- `dialogue.llp`: the story world (an evening: the cooking heats the flat, guests come, rain, night, music, someone
  rests, everybody steps out with the hob on) plus the whole ontology unchanged. Stages
  `world → act → remedies → price_remedies → talk`; `#interactive price_remedies` and `#interactive talk`.
- `story.py`: the driver, standing in for a runtime interact port. It schedules the round (the ontology's own links
  first: links take no weights), puts each pivotal menu to the person, draws the happenings (seeded), carries out what
  was agreed, and writes the story from the rules' `%%` sentences. Shared remedies reuse the round's answer.
  - `--person human`: you choose at the terminal.
  - `--person policy`: a simulated person with preferences (`--prefer`, `--consents`).
  - `--person sample`: draws from each new menu by weight.
- `plan_together.llp`: a cooperative dinner plan with two interactive stages for selection and consent.
  Run it with `story.py --plan`.
- `stories/`: generated evenings and dinner plans.

```sh
source ~/.cache/nina-sitl/pinned/env.sh
"$METIS_PY" experiments/interactive/story.py --person human --seed 3
```

## What the runtime needs: an interact port (proposal for metis-agent)

`#interactive` is honoured by the REPL and by `metisc --run` (the menu on stderr, the choice on stdin), not by the
runtime: Live samples every choice. metispy's kernel already has the plug: the sampler's
`policy(stage, counts, candidates)` reweights a stage's enabled clauses before the draw (kernel/filter.py calls it the
hook for "safety shields, behavior rows and drama managers"). Live passes none.

The port, at the domain agent:
1. **Defer.** For a stage named by `#interactive`, the policy does not draw. It hands the candidates to the runtime,
   and the member holds its beat.
2. **Ask.** The runtime turns the candidates into a question for the person, through the conversation contract's
   `say` with the options (the rules' `%%` sentences as the words; the weights as her prior, for the order or a
   recommendation).
3. **Answer.** The person's reply comes back as an utterance, mapped to one option (the voice model; or a button on her
   screen).
4. **Fire.** The policy puts all the weight on the chosen candidate and the member beats. No answer within the
   floor's time is the sampler's draw, or "not now".

This keeps the rules unchanged and the choice replayable: the answer is an input event in the log, as any utterance
is. It belongs upstream in metis-agent, and nothing here modifies it.

## How to judge it

Read the stories:
- Does the ontology offer sensible ways?
- Does the person's choice change the evening?
- Are the questions ones Nina would ask?

The household's preferences in `--person policy` are simulated, a test only.

## First findings (2026-12-03)

The original four stories in `stories/` record the first experimental version.
- `airing-household-s1` and `airing-household-s6`: a person who likes airing and agrees;
- `cautious-household-s3`: prefers cooling, refuses her lasting ideas;
- `runtime-today-sampled-s3`: every choice drawn by weight, as the runtime does today.

- **The ontology generates real choices.** The heat from the cooking gives "begin the airing | begin the cooling | not
  now"; stale air gives "airing | not now"; rest against music gives "lower the play | not now". The person's choice
  changes the evening: the air freshens, or not; the music is lowered, or not.
- **Her own care, unasked.** When everybody steps out with the hob on, her ontology finds unattended cooking: risk,
  an alert ("a person must hear of it") and her own proposal, the cooking paused.
- **The host's duties matter.** The ontology consumes its `at(..)` readings, and its conclusions outlive the beat
  unless taken back. The driver had to give fresh readings each round (from the story's truth, `on(C)`) and take
  everything back at the round's end but `going(..)` and the proposals still to be carried out (RUNTIME 1.4). Without
  this, the cooking vanished from the world, or an alert repeated after the cooking was paused.
- At seed 3 the cautious household and the sampler made the same choices in this first run.

## Shared remedies and lasting consent (2026-12-03)

The driver remembers which deeds and classes it has offered in the current round. If a later cause supports an
accepted option, the driver selects it for that cause and preserves the explanation. If the person passed over the
option, the driver offers only fresh alternatives and uses “not now” when the menu has nothing else. The next
round starts with a fresh answer. In all six runs the cooking and the guests both explain the stale air, with one
airing question. The scripted human runs cover both paths. Choosing airing started it once. Saying “not now”
left that round without airing or a repeat question.

After the guests arrive, the household reviews the hall-table project and finds nobody undertook the work. Nina
forms `idea(remove,entry)` and the ontology makes it a doubted lasting deed. The experiment asks explicitly whether
to take the task off the list. Yes removes it in the next world round. No keeps it on the list. The dinner review
adapts the disputed task and lack of agreement from Volume I, Book V, Chapter III (B05-C03).
[Canonical chapter](../../narratives/book-05-geometry-of-promises.md#chapter-iii-a-task-with-no-owner)

| Person mode | Seed | Shared airing | Hall-table answer | Hall-table result |
| --- | --- | --- | --- | --- |
| Human, scripted | 1 | Airing | Yes | Removed |
| Human, scripted | 3 | Not now | No | Kept |
| Policy, default | 1 | Airing | Yes | Removed |
| Policy, cautious | 3 | Airing | No | Kept |
| Sample | 1 | Airing | No | Kept |
| Sample | 3 | Airing | No | Kept |

The six stories and their JSON traces use the names `stories/interactive-{human,policy,sample}-s{1,3}`. The opening
heat question at seed 3 gets “not now” in all three modes. At seed 1 the policy later chooses cooling for the heat
while the human and sampler choose airing. The sampler refuses removal at both seeds. The seed 1 human and
policy runs verify the removal branch.

Run with the pinned Python and pass an output stem to save both formats.

```sh
"$METIS_PY" experiments/interactive/story.py --person sample --seed 1   --out experiments/interactive/stories/interactive-sample-s1
```

The human runs supplied these answers at the actual CLI prompts, in order.

- Seed 1 entered `1`, `yes`, `1`, `1` to take airing, remove the task, take airing again for the later heat, and lower the music.
- Seed 3 entered `3`, `2`, `no`, `2` to defer heat relief and airing, keep the task, and leave the music alone.
- The policy at seed 3 used `--prefer airing=1,cooling=3,not_now=1,lower=2,pause=1,shut=1 --consents none`. Seed 1 used the defaults.

## Planning dinner together

Volume I B01-C06 starts with a printer repair that runs long. The person can simplify dinner or pencil in a later
meal with the original menu. Elena's message opens a review of that decision. Keeping the simple menu and restoring
the original menu each require a choice. The story separates the agreed menu from the history of earlier decisions.
[Canonical chapter](../../narratives/book-01-small-universe-of-home.md#chapter-vi-the-dinner-that-nearly-didnt-happen)

Each menu shows the current menu, the agreed steps and what remains open. The story's rules use dependency and
inventory readings to propose deeds on classes. The real agency rules turn those ideas into `propose(D,K)` or
`suggest(D,K)` before the driver presents them. Listing a substitute, planning a timer and planning music use mild
deeds. Changing the menu or time and planning the start of cooking go through a separate yes/no confirmation.
Selecting “Something else” first lets the person look ahead at ingredients. After the experiment's modeled
alternatives run out, it leaves the current problem open for a suggestion. “Stop here” keeps the partial plan.

The driver gives agency's quiescent checks priority before it opens a menu. The pantry reading establishes that the
substitute is available. The final cooking step passes `option(begin,cooking)` to the existing planner sandbox,
which imagines `made(cooking)`. The transcript calls this a ready plan. Execution would need its own real-world
agency check and readings.

```sh
source ~/.cache/nina-sitl/pinned/env.sh
"$METIS_PY" experiments/interactive/story.py --plan --person human --seed 1
```

| Mode | Decisions | Result |
| --- | --- | --- |
| [Human, seed 1](stories/plan-together-human-s1.md) | 9 | Looks ahead at the substitute, keeps the simpler menu after Elena's message and finishes the plan. |
| [Policy, seed 3](stories/plan-together-policy-s3.md) | 9 | Explicitly restores the original menu, picks a timer before music and finishes the plan. |
| [Sample, seed 1](stories/plan-together-sample-s1.md) | 10 | Restores the original menu, declines cooking and leaves preparation open with the other decisions retained. |

The human transcript used answers supplied at the real prompts. They were `1`, `1`, `2`, `yes`, `1`, `1`,
`1`, `1`, `yes`. The policy used `--consents all --prefer vegetables=20,menu=20,on=2,list=20,dish=20,else=0,here=0`.
A separate sample run at seed 2 exercised “Stop here” after two refusals and left the dinner goal open.

## Planning in conversation

`story.py --person voice --persona "…"` opens the dinner experiment. One pi-core session with Gemini Flash voices
the rule cards and one local gpt-oss:20b session plays the host. Each card includes the current menu, agreed steps
and open decisions. The host sees the public context and option words. Flash selects a grounded option through
`choose`. The driver records wishes outside the card in the transcript. Only a valid choice advances the plan.
If the conversation ends without one, the transcript ends with the card still held.

```sh
source ~/.cache/nina-sitl/pinned/env.sh
set -a
. ~/.config/metis/openrouter.env
set +a
(cd sitl/voice && GOTOOLCHAIN=go1.26.11 GOPROXY=off GOFLAGS=-mod=mod go build -o voice .)
"$METIS_PY" experiments/interactive/story.py --person voice --persona "$persona" --seed 1 --out /tmp/plan-voice
```

The two JSON traces include their full persona prompts, cards, spoken exchanges, tool selections and any extra
requests. The Markdown stories keep the reported dialogue beside the plan state.

| Host persona | Rule cards | Spoken messages | Wall time | Result |
| --- | ---: | ---: | ---: | --- |
| [Keep it simple](stories/plan-voice-simple.md) | 7 | 21 | 35.2 s | Kept the simple menu after Elena's message and finished the cooking plan. |
| [Change their mind](stories/plan-voice-change.md) | 8 | 24 | 39.5 s | Restored the roast vegetables after Elena's message, confirmed the change and finished the cooking plan. |

These runs used seed 1. Both kept music open as an optional decision. Each selected event matched the host's
spoken answer, and cooking entered the draft only after the separate yes. The measured model calls accounted
for 30.8 seconds and 34.6 seconds respectively. Both runs left actual cooking ahead of the household.

The voice still sometimes treated a proposal as settled. In the simple-menu run it said “I've updated the plan”
after the first preference, while the next card still showed the menu as undecided and asked for confirmation.
The change-minded run called a timer option “set a timer” on one card. The grounded event recorded a timer in
the plan. In the simple run the simulated host skipped its stated preference to plan music first.

In the first pilots, Flash treated the confirmation as an old card and tried to pass on requests for steps
outside it. Those decisions stayed held. Giving each new card its own question and using a specific question
for the review after Elena's message made the next decision clearer. An intermediate simple-menu run reached
preparation and then held on an empty Flash turn. The saved simple-menu run is the subsequent sequential run.
