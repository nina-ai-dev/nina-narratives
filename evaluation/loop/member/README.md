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
| `lemmas.llp` | fifteen generic rules over her own tables (no quality, class or deed is named) |
| `imagine.llp` | one rule: a deed that went out is carried through by the plan unit's effects |
| `01`..`05-*.repl` | five traces by hand |
| `matrix.py`, `matrix.out` | every wish her tables can pose, through the same lemmas |

    cd evaluation/loop/member && metis member.llp < 01-stale-air-cooking.repl
    python3 matrix.py          # about 12 minutes

The metis shell is metispy's (`ontology/pysim.py` says where it is looked for).

## The lemmas

- **L0 `lemma_wish`, `lemma_explained`**: a wish (`wish(Q)`) is taken up as her pursuit rules take it, asks why by
  itself, and is marked `unexplained`; a cause found takes the mark away. "No cause known" is the mark still there
  when her rules have nothing more to say (linear logic has no "not").
- **L1 `lemma_carry`** (a `qui` link), **`lemma_carry_sought`**: what her agency made her own to do (`propose`) is
  done (`doing`): nothing stops at "I would".
- **L2 `lemma_ask`, `lemma_agreed`, `lemma_declined`**: what is a person's to decide (`suggest`) is asked; their
  `yes` or `no` is the only thing waited for. (No case here produced a suggestion: not exercised.)
- **L3 `lemma_try_against`** (a `qui` link): a wish still unexplained when the stage is quiet: what works against
  it (`against`) is an idea of hers like any other, and her agency says whose it is to do.
- **L4 `lemma_keep_budget`, `lemma_keep_patience`**: the budget is the member's own. What her pursuit rules leave
  for her host to keep (`budget_now`, `patience_now`) is kept here.
- **L5 `lemma_back`**: her host says a deed is done and has had its time (`done`): the world has answered it.
- **L7 `lemma_round`** (a `qui` link): a deed done for a wish that is still open is a round that brought nothing, a
  round of the member's own. Her pursuit rules judge it as they are (`no_progress`, `stuck`, `spent`), and the way
  is marked `failed`.
- **L6 `lemma_again`, `lemma_sought`, `lemma_not_again`**: her rules said go on: they look again from the cause
  (the occurrence is given back, and her own rules explain it and pool the ways anew); a way that failed is dropped
  where the ways are pooled (stage `remedies`), so it is never priced again.
- **L8 `lemma_no_way`, `lemma_no_way_blind`** (`qui` links): no way is left: the stop is here.

Priority is by structure only, as in the catalog's river crossing: a rule in a stage goes before a link, and a
link's premise is a mark that exists only when it is its turn. LLP has no "not" and no order among links.

## The budget

Inside one run nothing needs a budget: every rule consumes something, and quiescence ends it. Her budget was made to
bound her model's recursion, a round a model call. On a member that keeps its state the only thing that can go on
without end is what comes back from outside: each answer of the world can enable the same rules again. Two things
end that here:

- **Ways are linear.** A way that failed is marked and dropped, so it is tried once. With no way left her rules
  find the same thing however often they look, so the member stops at once (L8). The first version counted her
  patience down by looking again twice; that pass could learn nothing.
- **Her budget and patience count what the world answered**, nothing else: a deed done that left the wish open costs
  one of each (L7, her `no_progress`), and her own `stuck` and `spent` end a wish whose ways keep failing. That is
  a price, what a wish is worth of deeds in the home, not a bound on inference.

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
   pushes it there): 21 of 31 reach `satisfied` by themselves, 9 to 20 firings. The other 10 are gaps in her
   rules, found by generating:
   - noise: her remedy proposes `pause` for what makes it (washing, cleaning, play), and the plan unit has no effect
     rule for `pause`: the deed goes out and nothing is imagined of it;
   - noise from a storm, humidity low, freshness high, noise low: nothing works against them and nothing is said;
   - a level is noticed by itself only where it is `amiss` (temperature, freshness low): L0 makes a wish ask why.
5. **When the world does not answer** (`04`: the airing is done, the reading stays low): the member makes a round
   of it, her `no_progress` takes one of the budget (eight to seven) and one of her patience, her rules look again,
   the airing is dropped as failed, no way is left, and it ends in `given_up(wish,freshness,fair,stuck)`: 19 firings
   after the world's answer, no model. Before these lemmas the member sat quiet with the wish open.
   **A second way** (`05`: damp air, cooking, dry outside): airing goes out first and changes nothing; the round is
   judged, her rules look again, airing is dropped, dehumidifying goes out; the world answers and the wish is
   `satisfied`, with budget seven and patience one left.
6. **Direction**: with heating going on and the temperature high the member begins cooling; with cooling going on
   and the temperature low it begins heating. Opposing won over ending what pushes it. A lemma or a weight is
   needed that prefers taking the cause away.

Not done: a deed and the wish it serves are not tied (with two wishes open a deed's failure would be judged
against either); a second cause with its own ways pending when a way is sought; leftovers a host used to take away
(`want` tokens no way collected, `tried`) stay and pile up; the weights (each run sampled once; `05` fixes its seed);
waiting for the world is her host's (`done` says the deed has had its time); a host that binds `doing`, `asks` and
`done` to ports; any comparison with her live loop on the same cases. Also found: for a room too warm with the
heating on her tables know only cooling (`eases` covers noise alone), so there is no second way to take.
