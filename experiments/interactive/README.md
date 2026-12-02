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
  was agreed, and writes the story from the rules' `%%` sentences.
  - `--person human`: you choose at the terminal.
  - `--person policy`: a simulated person with preferences (`--prefer`, `--consents`).
  - `--person sample`: every choice drawn by its weight, which is what the runtime does today.
- `stories/`: generated evenings, for reading.

```sh
source ~/.cache/nina-sitl/pinned/env.sh
python3 experiments/interactive/story.py --person human --seed 3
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

Stories in `stories/`:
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
- **Open: one question per cause.** When two causes share a remedy (the cooking and the guests both make the air
  stale), the person is asked twice. A dialogue should merge identical options across causes into one question.
- **Open: the yes/no on her own lasting ideas (`talk`) was never reached.** This story world gives her no lasting
  idea; the consent tested so far is the choice among options.
- **Open:** the cautious household and the sampler happen to tell the same evening at seed 3; more seeds are needed
  to see the contrast.
