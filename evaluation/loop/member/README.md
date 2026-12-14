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
| (her ontology) | THE UNIT IS HER ONTOLOGY'S NOW: `ontology/behavior/pursuit/pursuit.llp` and `answer.llp` (plan step 2 of subject rules-run-on, 2026-12-14). It was written here first (`lemmas.llp` until 2be8c52, then `pursuit/pursuit.llp` until 1d48a2b); the members here include her ontology as it is |
| `imagine.llp` | the world imagined: a deed is carried through by the plan unit's effects, then counts as done |
| `imagine-person.llp` | the person imagined: their answer as a choice point (two clauses) |
| `fixture-lasting.llp` | ONE FACT THAT IS NOT HER KNOWLEDGE: a lasting way, so that a wish reaches a person's yes |
| `port/` | the member as a composition's director, bound to the runtime's choice port: `domains/` (with `director/choices.yaml`) and `port_test.go` |
| `01`..`11-*.repl` | eleven traces by hand |
| `matrix.py`, `matrix.out` | every wish her tables can pose, through the same lemmas |

    cd evaluation/loop/member && metis member.llp < 01-stale-air-cooking.repl
    python3 matrix.py          # about 20 minutes

The metis shell is metispy's (`ontology/pysim.py` says where it is looked for). `01`, `02` run on `member.llp`;
`03`, `04`, `05`, `08`, `11` on `member-home.llp`; `06`, `07`, `10` on `member-ask-home.llp`; `09` on `member-ask.llp`.

## The normalised unit

**Now in her ontology** (`ontology/behavior/pursuit/`, with its own traces 21-25 and the generated cases): this
section describes it; three names differ there (`wayless` for `idle`, `pursuit_over` for `ended`, and a person's yes
and no are `answer.llp`), and a deed goes out only when a wish waits on it, so a host that keeps nothing can ask
the same unit as before.

The maintainer, 2026-12-14: "normalize the pursuit with the lemmas". `pursuit/pursuit.llp` is one unit for the whole
recursion. No quality, class or deed is named in it: every rule is over her own tables.

**As in her unit, to the letter:** the base case (`reached`, `explained`, `explained_far`), the progress rule
(`saw`, `progress`, `no_progress`), the two stops (`stuck`, `spent`), the relative words (`relative`,
`relative_read`, `relative_beyond`, `enough`), her model's supposed cause and its bound (`supposed_local`,
`supposed_far`, `not_on_a_guess`), a person asked (`asked_a_person`). Its tables (`behavior/pursuit/facts.llp`).

**Changed because the member keeps its state:**

- **One budget, one patience, counted in place.** Her unit reads `budget`/`patience` (told again every beat) and
  leaves `budget_now`/`patience_now` (for her host to keep). Here each verdict takes the token and gives it back
  changed. A pursuit that is over takes them with it (`ended`, `settle`).
- **`raise_question` once.** Her unit has it twice (`raise_question_later`: "in any later beat, from the budget
  the world keeps"): the same rule for the two names of one token.
- **A round has two sources.** Her model's (`round` and `gained` from her host, as today: `11`) and the member's
  own (`world_round`: the world answered a deed that was out for a wish, and the wish is still open).

**Added, a wish's ways (the lemmas):**

- **`wish_right`, `take_up_wish`, `wish_look`, `wish_explained`**: a wish is taken up, asks why by itself, and is
  marked `unexplained`; a cause found takes the mark away. "No cause known" is the mark still there when her rules
  have nothing more to say (linear logic has no "not").
- **The tie `way_wait`, `way_wait_drawn`, `way_wait_asked`, `way_found`, `way_once`**: an idea her agency made an
  act is a way for an open wish that has none out, and the wish waits on it (`waits_on(Q, D, K)`). The test is her
  remedy unit's own (what the deed is against, eases, shuts out; for a deed that draws from elsewhere, that it
  reads different there). A deed may be waited on by several wishes; a wish waits on one deed. Everything after is
  per wish: the world's answer, the round, the way closed.
- **`way_carry`** (a `qui` link): a mild deed her agency made her own (`propose`) is done (`doing`): nothing stops
  at "I would". A lasting one is left to her agency, which makes it a suggestion.
- **`way_ask`** (a link), **`way_agreed`, `way_declined`, `way_refused`**: what is a person's to decide (`suggest`)
  is asked; a yes (`chosen`) sends the deed out; a no (`declined`) closes that way for each wish that waited on it,
  and the wish looks for another. Nothing is counted for a no: a person answered; the world was not tried.
- **`way_back`, `way_served`, `way_over`, `world_round`**: her host says a deed is done and has had its time
  (`done`); for each wish that waited on it the world has answered. Still open, it is that wish's round, which
  brought nothing; her verdicts judge it and the way is closed for that wish.
- **`way_relook`, `way_again`, `way_sought`, `way_not_again`**: go on with no way out: her rules look again from
  the cause (the occurrence is given back, and her own rules explain it and pool the ways anew); a way closed for
  that wish is dropped where the ways are pooled (stage `remedies`). `way_out_still`: go on while a deed is out.
- **`way_blind`** (a link), **`way_against`**: a wish still unexplained when the stage is quiet: what works against
  the level (`against`) is an idea of hers like any other.
- **`no_way`, `no_way_blind`** (links): no way is left: the stop is here, and it is said.
- `wish_rests` and the like: what a host that wipes used to take away.

Priority is by structure only, as in the catalog's river crossing: a rule in a stage goes before a link, and a
link's premise is a mark that exists only when it is its turn. LLP has no "not" and no order among links. Every
rule is grounded over her tables' ways only (`way_for`, `way_of`, `applying`): left free, deed and class ground a
rule over every pair. `sitl/ground.py` holds the member's director to its limit: the largest rule has 4,482
instances (over every cause a level may have, as her `explained`); `way_again` had 13,446 before it was two steps.

**Not carried over into her ontology.** Her director asks her unit one question a beat and takes the conclusions
away (nina-live `core/pursuit.go`, `core/loop.go`; metis-runtime `ontolink`); her traces (`behavior/pursuit/sim`)
and the generated cases (`gen.py pursuit`) certify that contract. Putting this unit in the place of hers is three
changes that go together: her rules, her director's binding (what stays between beats: `port/` does it with
`Keep`: everything), and her host (it stops telling the state again, and gives `done` and the answers). It needs
its own certification and the maintainer's word; it is not started.

## The budget

Inside one run nothing needs a budget: every rule consumes something, and quiescence ends it. Her budget was made to
bound her model's recursion, a round a model call. On a member that keeps its state the only thing that can go on
without end is what comes back from outside: each answer of the world can enable the same rules again. Two things
end that here:

- **Ways are linear.** A way that brought nothing is closed for that wish and dropped, so it is tried once. With no
  way left her rules find the same thing however often they look, so the member stops at once (`no_way`).
- **Her budget and patience count what the world answered**, nothing else: a deed done that left the wish open costs
  one of each (`world_round`, her `no_progress`), and her own `stuck` and `spent` end a wish whose ways keep failing. That is
  a price, what a wish is worth of deeds in the home, not a bound on inference.

## A person's answer is a choice point

The maintainer's question (2026-12-14): should yes and no be a choice point, as the runtime has them (metis-lang
spec 17, "runtime choice declarations"; metis-runtime `pkg/metishome/choice.go`, `CHOICE.md`; her remedy unit's
`offer.llp`)? Yes. What the shell shows:

- **As a reading only** (`06`, in a home): the question stands, and `query doing(end,washing) 10` answers 0,
  "impossible, no event can produce it". The member cannot think past the question: nothing in it makes the answer.
- **As a choice point** (`09`, `imagine-person.llp`): two instances compete for the question (`imagine_yes`,
  `imagine_no`), and the same query answers 0.5: the deed comes to be in half the futures. The number is no
  knowledge of the person (no weight is given: the two are drawn evenly); what it shows is that a query, a plan and
  a `whatif` can go through the answer.

And bound to the runtime's port (`port/`, `go test`, metis-runtime 0ff8723 with metis-lang 12c19ce's runtime): the
member is a composition's director under the runtime's home service, and it keeps its state: every atom goes in as a
question whose conclusions all stay (`Keep`: everything), where her director today has them taken away again.

- **Unbound it does not start** (`when_isolated: refuse`): a home that cannot ask must not draw a person's yes to a
  lasting deed. The draw is for thinking ahead only: a query, a fork, the planner.
- **Bound, nothing is drawn.** The two clauses are masked; the question is a card for the owner with two options;
  the deed does not go out; two more beats change nothing, and the wish, its budget and the tie are still there.
- **Yes is one reading**, her offer unit's own: `chosen(D, K, Q, L)`, the deed with the reading it is for, so her
  rules take a yes back when the reading has changed (`withdraw_choice`). The deed goes out, tied to its wish. A
  guest's answer to the owner's card is refused by the runtime.
- **No is one reading**: `declined(D, K)`. The port had none (an offer could only lapse): metis-runtime 0ff8723 lets
  an option's reading be a ground `declined(..)` atom, validated, journalled and replayed as a `chosen(..)`. The way
  is closed for the wish as refused, nothing goes out, budget and patience are what they were.

What is left of the question:

1. **Which way and whether are one card.** Her offer unit already asks a person which of the ways, per reading. A
   suggestion is that card with one way on it, and "leave it" beside it. As her rules stand the two are asked one
   after the other (`10`, with the fixture): a person picks ending the washing from the card (`take_choice`), her
   agency makes the lasting deed a suggestion all the same (`own_lasting`, `consent_default`, `own_doubted`), and
   they are asked again. The card also holds one way of a kind only (finding 10).
2. **Her live host asks a suggestion another way** (nina-live's held calls: one registry, the question on every
   screen). The port and that registry are two mechanisms for one thing; this experiment does not join them.
3. **The answer's weight.** Unweighted, the imagined person says yes half the time. A weight port for it (how often
   this person said yes to this kind of deed) is what the probabilistic surprise of spec 19 would fit. Not done.

## Her pursuit unit beside this one

The maintainer's question: is `behavior/pursuit` the same thing, as a partial implementation? The same recursion,
and each had the half the other lacked.

| | her pursuit unit | the normalised unit |
|---|---|---|
| its state | told again every beat (`pursuing`, `budget`, `patience`), kept by Go (`budget_now`, `patience_now`) | stays in the member: one token each |
| what a round is | an edge from her host: a step of her agent loop | that, and a deed the world answered, for the wish it was for |
| what it brought | an edge from her host (`gained`) | that; for the member's own round, read from the state: the wish is still open |
| which way next | her model's choice | her remedy rules again, less the ways closed |
| what was tried | nowhere | `closed(D, K, Q, W)` |
| carrying, asking | Go (her acting task, the held calls) | `way_carry`, `way_ask`, the choice port |
| no way left | counted down by her patience | said at once |
| questions inside a wish, relative words, her model's supposed cause | there | the same rules |

Still narrower than it should be: the member's own round always counts as nothing gained (her `gain` has `moved`
and `acted`; with three levels a reading that moved and is not right has overshot); a question's pursuit generates
nothing by itself (her model goes on, as today); a wish is on a quality only.

## What was found

1. **As her rules stand**, on a member that keeps its state (`behavior/plan/sandbox.llp`, stale air, cooking going
   on): 13 firings, then quiet at `propose(begin,airing)`. `query level_is(freshness,here,fair) 10` answers 0:
   "impossible, no event can produce it". Her rules end at a proposal; no rule carries it to its effect or looks
   whether it came.
2. **With the lemmas** (`01`): `query satisfied(wish,freshness,fair) 30` answers 1 before anything has run, and
   `run` reaches `satisfied` in 20 firings; `why satisfied(...)` gives the chain from the wish to the base case.
   With no cause known (`02`): by `way_blind` and `way_against`.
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
   A level is noticed by itself only where it is `amiss` (temperature, freshness low): `wish_look` makes a wish ask why.
5. **When the world does not answer** (`04`: the airing is done, the reading stays low): the member makes a round
   of it, her `no_progress` takes one of the budget (eight to seven) and one of her patience, her rules look again,
   the airing is dropped as closed, no way is left, and it ends in `given_up(wish,freshness,fair,stuck)`: about
   twenty firings after the world's answer, no model. Before these lemmas the member sat quiet with the wish open.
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
   (`own_lasting`, `consent_default`, `own_doubted`), the member asks and nothing goes out; on a yes the deed goes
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

12. **Her model's rounds, in place** (`11`): with the airing out and the world silent, a round of her model's that
    learned something is progress (budget eight to seven, the patience whole); two that brought nothing run the
    patience down (five, zero); the next is her own stop, and the budget and patience go with the pursuit. One
    token each, never told again.

Not done: a lasting deed her
agency weighed and let pass (`propose` with `weigh`: left where it is); an idea her agency makes no act of leaves
its wish waiting on nothing; a second cause with its own ways pending when a way is sought; leftovers (`want`
tokens no way collected, `option` with no effect rule) stay; the weights (each run sampled once; `05` to `08` fix
their seeds); waiting for the world is her host's (`done` says the deed has had its time); a host that binds
`doing` and `done` to ports (the answer's port is bound in `port/`); any comparison with her live loop on the same cases. Also found:
for a room too warm with the heating on her tables know only cooling (`eases` covers noise alone).
