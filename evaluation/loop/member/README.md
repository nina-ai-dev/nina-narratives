# A member that is not wiped (experiment, 2026-12-14)

**Status: an experiment, unvalidated. Nothing here is in her ontology, her director or her certification.**

The maintainer's question: her rules are asked one question at a time, as one beat whose conclusions her host takes
away again (`ontology/LOOP.md`; `pursuit.llp`: "her rules alone reach their end at once and learn nothing"). Metis
is generative: a program runs many steps on its own state, and the shell's `query ATOM N` asks a question of that
state. What do her rules do when they are run that way, and what is missing for them to run on?

## What is here

| file | what |
|---|---|
| `member.llp` | her composed ontology, the plan unit's effect rules as the imagined world (as `behavior/plan/sandbox.llp`), the lemmas |
| `member-home.llp` | the same with nothing imagined: a deed goes out, the script plays her host and the world |
| `member-ask.llp`, `member-ask-home.llp` | the two with `fixture-lasting.llp` |
| `lemmas.llp` | 29 generic rules over her own tables (no quality, class or deed is named) |
| `imagine.llp` | the world imagined (a deed is carried through by the plan unit's effects, then counts as done) and the person imagined (their answer: a choice point) |
| `fixture-lasting.llp` | ONE FACT THAT IS NOT HER KNOWLEDGE: a lasting way, so that a wish reaches a person's yes |
| `choices.yaml` | how the person's answer would be declared to the runtime's choice port. Not run against the runtime |
| `01`..`10-*.repl` | ten traces by hand |
| `matrix.py`, `matrix.out` | every wish her tables can pose, through the same lemmas |

    cd evaluation/loop/member && metis member.llp < 01-stale-air-cooking.repl
    python3 matrix.py          # about 20 minutes

The metis shell is metispy's (`ontology/pysim.py` says where it is looked for). `01`, `02` run on `member.llp`;
`03`, `04`, `05`, `08` on `member-home.llp`; `06`, `07`, `10` on `member-ask-home.llp`; `09` on `member-ask.llp`.

## The lemmas

- **L0 `lemma_wish`, `lemma_explained`**: a wish (`wish(Q)`) is taken up as her pursuit rules take it, asks why by
  itself, and is marked `unexplained`; a cause found takes the mark away. "No cause known" is the mark still there
  when her rules have nothing more to say (linear logic has no "not").
- **The tie `lemma_wait`, `lemma_wait_drawn`, `lemma_wait_asked`, `lemma_found`, `lemma_once`**: an idea her agency
  made an act is a way for an open wish that has none out, and the wish waits on it (`waits_on(Q, D, K)`). The test
  is her remedy unit's own (what the deed is against, eases, shuts out; for a deed that draws from elsewhere, that
  it reads different there). A deed may be waited on by several wishes; a wish waits on one deed. Everything after
  is per wish: the world's answer, the round, the way closed.
- **L1 `lemma_carry`** (a `qui` link): a mild deed her agency made her own (`propose`) is done (`doing`): nothing
  stops at "I would". A lasting one is left to her agency, which makes it a suggestion.
- **L2 `lemma_ask`** (a link), **`lemma_agreed`, `lemma_declined`, `lemma_refused`**: what is a person's to decide
  (`suggest`) is asked; `yes` sends the deed out; `no` closes that way for each wish that waited on it, and the wish
  looks for another. Nothing is counted for a no: a person answered; the world was not tried.
- **L3 `lemma_blind`** (a link), **`lemma_try_against`**: a wish still unexplained when the stage is quiet: what
  works against the level (`against`) is an idea of hers like any other, and her agency says whose it is to do.
- **L4 `lemma_keep_budget`, `lemma_keep_patience`**: the budget is the member's own. What her pursuit rules leave
  for her host to keep (`budget_now`, `patience_now`) is kept here.
- **L5 `lemma_back`, `lemma_served`, `lemma_over`**: her host says a deed is done and has had its time (`done`): the
  world has answered it, for each wish that waited on it.
- **L7 `lemma_round`** (a link): a deed done for a wish that is still open is a round that brought nothing for that
  wish, a round of the member's own. Her pursuit rules judge it as they are (`no_progress`, `stuck`, `spent`), and
  the way is closed for that wish.
- **L6 `lemma_again`, `lemma_sought`, `lemma_not_again`**: her rules said go on: they look again from the cause (the
  occurrence is given back, and her own rules explain it and pool the ways anew); a way closed for that wish is
  dropped where the ways are pooled (stage `remedies`).
- **L8 `lemma_no_way`, `lemma_no_way_blind`** (links): no way is left: the stop is here, and it is said.
- `lemma_no_longer`, `lemma_rest`, `lemma_rest_stopped`, `lemma_refusal_over`: what a host that wipes used to take away.

Priority is by structure only, as in the catalog's river crossing: a rule in a stage goes before a link, and a
link's premise is a mark that exists only when it is its turn. LLP has no "not" and no order among links. Every
rule is grounded over her tables' ways only (`way_for`, `way_of`, `applying`): left free, deed and class ground a
rule over every pair, and the member did not load in five minutes.

## The budget

Inside one run nothing needs a budget: every rule consumes something, and quiescence ends it. Her budget was made to
bound her model's recursion, a round a model call. On a member that keeps its state the only thing that can go on
without end is what comes back from outside: each answer of the world can enable the same rules again. Two things
end that here:

- **Ways are linear.** A way that brought nothing is closed for that wish and dropped, so it is tried once. With no
  way left her rules find the same thing however often they look, so the member stops at once (L8).
- **Her budget and patience count what the world answered**, nothing else: a deed done that left the wish open costs
  one of each (L7, her `no_progress`), and her own `stuck` and `spent` end a wish whose ways keep failing. That is
  a price, what a wish is worth of deeds in the home, not a bound on inference.

## A person's answer is a choice point

The maintainer's question (2026-12-14): should yes and no be a choice point, as the runtime has them (metis-lang
spec 17, "runtime choice declarations"; metis-runtime `pkg/metishome/choice.go`, `CHOICE.md`; her remedy unit's
`offer.llp`)? What the shell shows:

- **As a reading only** (`06`, in a home): the question stands, and `query doing(end,washing) 10` answers 0,
  "impossible, no event can produce it". The member cannot think past the question: nothing in it makes the answer.
- **As a choice point** (`09`, `imagine.llp`): two instances compete for the question (`imagine_yes`, `imagine_no`),
  and the same query answers 0.5: the deed comes to be in half the futures. The number is no knowledge of the
  person (no weight is given: the two are drawn evenly); what it shows is that a query, a plan and a `whatif` can
  go through the answer.
- That is the port's own shape: the clauses are drawn where the member is isolated and masked where it is bound,
  and bound, the answer comes as a reading at the next beat, validated against the open card and recorded for
  replay. `choices.yaml` here declares it so. It was NOT run against the runtime.

What the port asks of us, read from its code and spec and not tried:

1. **The draw must never act in a home.** The answer authorizes a lasting deed, so the stage declares
   `when_isolated: refuse` (the spec says so for authorization): a home that cannot ask does not start. The draw is
   for thinking ahead only: a query, a fork, the planner.
2. **The port has no "no".** Its one reading is `chosen(..)` (the runtime accepts no other name), and her offer unit
   uses it for which way a person picked (`chosen(deed, class, quality, level)`). A decline is no reading today: an
   offer nobody answers is withdrawn when the reading changes. A no needs an option of its own.
3. **Which way and whether are one card.** Her offer unit already asks a person which of the ways, per reading, and
   its `chosen(E, K, Q, L)` carries the tie this experiment had to build (the deed with the quality and level it is
   for). A suggestion is that card with one way on it, and "leave it" beside it. As her rules stand the two are
   asked one after the other (`10`, with the fixture): a person picks ending the washing from the card
   (`take_choice`), her agency makes the lasting deed a suggestion all the same (`own_lasting`, `consent_default`,
   `own_doubted`), and they are asked again. The card also holds one way of a kind only (finding 10).

## Her pursuit unit and these lemmas

The maintainer's question: is `behavior/pursuit` the same thing, as a partial implementation? In part, and the
other part is the reverse.

- **The same recursion.** `take_up`, the base case (`reached`), budget and patience, the verdicts (`no_progress`,
  `stuck`, `spent`): these are used here unchanged. The lemmas judge nothing themselves.
- **Pursuit is the judge without the generator, shaped for a member that is wiped.** Its header says so. What it
  leaves to her host and her model is what the lemmas do in rules:

  | | her pursuit unit today | here |
  |---|---|---|
  | its state | told again every beat (`pursuing`, `budget`, `patience`), kept by Go (`budget_now`, `patience_now`) | stays; L4 is only the shim between the two names |
  | what a round is | an edge from her host: a step of her agent loop | L7: a deed the world answered, for the wish it was for |
  | what it brought | an edge from her host (`gained`: learned, moved, acted, asked, none) | read from the state: the wish is still open |
  | which way next | her model's choice | her remedy rules again, less the ways closed (L6) |
  | what was tried | nowhere | `closed(D, K, Q, W)` |
  | carrying, asking | Go (her acting task, the held calls) | L1, L2 |
  | no way left | counted down by her patience | said at once (L8) |

- **The lemmas are the partial ones where pursuit is wide.** Pursuit has questions as pursuits of their own, paid
  from the wish's budget (`raise_question`), relative words (`toward`, `felt`, `beyond`, `enough`), her model's
  judgement as a graded cause (`supposed`, `guess`, `not_on_a_guess`), and gains of several kinds. The lemmas have
  wishes on a quality only, and every answer that leaves the wish open counts as nothing.
- So neither is the whole. One unit would be pursuit rewritten for a member that keeps its state: one `budget`
  token, counted in place; the round made by the member where the world answered; the gain read from the state; the
  ways and their closing with it; and her model's rounds (reading, asking, supposing) as one more source of rounds
  beside the world's answers. That is a change to her rules, her director's binding and her host, with its own
  certification. Nothing of it is done here.

## What was found

1. **As her rules stand**, on a member that keeps its state (`behavior/plan/sandbox.llp`, stale air, cooking going
   on): 13 firings, then quiet at `propose(begin,airing)`. `query level_is(freshness,here,fair) 10` answers 0:
   "impossible, no event can produce it". Her rules end at a proposal; no rule carries it to its effect or looks
   whether it came.
2. **With the lemmas** (`01`): `query satisfied(wish,freshness,fair) 30` answers 1 before anything has run, and
   `run` reaches `satisfied` in 20 firings; `why satisfied(...)` gives the chain from the wish to the base case.
   With no cause known (`02`): 9 firings, by L3.
3. **In a home** (`03`): the deed goes out, the script asserts what was done and what is read, and the member goes
   on from where it stood to `satisfied`. Its budget, its cause and its pursuit were never told again.
4. **Every wish her tables can pose** (`matrix.out`: five qualities, low and high, no cause and each occurrence that
   pushes it there; the world imagined): 21 of 31 reach `satisfied` by themselves, 15 to 24 firings. 7 end in her
   own stop, said (`given_up`): nothing works against the level and no cause is known (humidity low, noise low and
   high, freshness high), or the one way was thought through and brought nothing (noise from washing, cleaning,
   play: the plan unit has no effect rule for `pause`, and `lower` needs the occurrence her `local` consumed,
   finding 11). 3 end with nothing said: a cause is known and her rules pool no way for it (dehumidifying going on
   and the air dry; airing going on and the air "too fresh"; noise from a storm), so no look ends and no lemma here
   sees it. All ten are gaps in her rules, found by generating.
   One row's query answers 0.5 (noise, play): when her rules look again the occurrence is given back, and the
   `option` left from the first try meets it in half the orders. An artifact of this experiment's leftovers, not a
   way she has.
   A level is noticed by itself only where it is `amiss` (temperature, freshness low): L0 makes a wish ask why.
5. **When the world does not answer** (`04`: the airing is done, the reading stays low): the member makes a round
   of it, her `no_progress` takes one of the budget (eight to seven) and one of her patience, her rules look again,
   the airing is dropped as closed, no way is left, and it ends in `given_up(wish,freshness,fair,stuck)`: 19 firings
   after the world's answer, no model. Before these lemmas the member sat quiet with the wish open.
   **A second way** (`05`: damp air, cooking, dry outside): airing goes out first and changes nothing; the round is
   judged, her rules look again, airing is dropped, dehumidifying goes out; the world answers and the wish is
   `satisfied`, with budget seven and patience one left.
6. **Direction**: with heating going on and the temperature high the member begins cooling; with cooling going on
   and the temperature low it begins heating. Opposing won over ending what pushes it. A lemma or a weight is
   needed that prefers taking the cause away.

7. **The tie** (`08`: stale air with cooking, cold with the cooling on; both wishes at once): airing and heating go
   out, each waited on by its own wish. Both are done; the air is fair, the temperature is not. The air's wish is
   `satisfied` with its budget untouched (eight); the temperature's gets the round (seven), its heating is closed,
   no way is left, and it alone is given up. The first tie, by her offer unit's table (`offerable`), was wrong: it
   says airing is a way for the temperature (it draws from outside) whatever is read outside, and the temperature's
   wish waited on the airing. The tie now asks what her `by_drawing` asks.
8. **A person's yes** (`06`, with the fixture): ending the washing would last, so her agency makes it a suggestion
   (`own_lasting`, `consent_default`, `own_doubted`), the member asks and nothing goes out; on `yes` the deed goes
   out, the world answers, `satisfied`. **A person's no** (`07`): the way is closed for the wish as refused, budget
   and patience are untouched, her rules look again, and here find no other way: `given_up`.
9. **Without the fixture no wish reaches a person.** In her tables every way for a quality is a mild deed (begin a
   function, pause a procedure, shut an opening), so her agency makes each her own. The yes and no path exists in
   her rules and no reading of a room leads to it.
10. **One draw a kind of way.** Her remedy rules pool one option for each kind of way (`remedy_work` is one token:
    one `by_easing`, one `by_opposing`), drawn. With two easing deeds for the washing (pause, and the fixture's end)
    a look pools one of them; in `07` the look after the no drew the refused one again, dropped it, and stopped,
    and the pause was never pooled. Looking again is not exhaustive as her rules stand.
11. **An occurrence explains once.** Her `local` consumes `at(C, here)` when it explains a level (her host tells it
    again every beat). On a member that keeps its state: two wishes with one cause, and the second is unexplained;
    and the imagined world cannot end what explains (the plan unit's `stop` needs the occurrence).

Not done: run against the runtime's choice port (`choices.yaml` is read from the spec only); a lasting deed her
agency weighed and let pass (`propose` with `weigh`: left where it is); an idea her agency makes no act of leaves
its wish waiting on nothing; a second cause with its own ways pending when a way is sought; leftovers (`want`
tokens no way collected, `option` with no effect rule) stay; the weights (each run sampled once; `05` to `08` fix
their seeds); waiting for the world is her host's (`done` says the deed has had its time); a host that binds
`doing`, `asks`, `done`, `yes` and `no` to ports; any comparison with her live loop on the same cases. Also found:
for a room too warm with the heating on her tables know only cooling (`eases` covers noise alone).
