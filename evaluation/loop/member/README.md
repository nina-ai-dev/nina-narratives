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
| `lemmas.llp` | six generic rules over her own tables (no quality, class or deed is named) |
| `imagine.llp` | one rule: a deed that went out is carried through by the plan unit's effects |
| `01`..`04-*.repl` | four traces by hand |
| `matrix.py`, `matrix.out` | every wish her tables can pose, through the same lemmas |

    cd evaluation/loop/member && metis member.llp < 01-stale-air-cooking.repl
    python3 matrix.py          # about 12 minutes

The metis shell is metispy's (`ontology/pysim.py` says where it is looked for).

## The lemmas

- **L0 `lemma_wish`, `lemma_explained`**: a wish (`wish(Q)`) is taken up as her pursuit rules take it, asks why by
  itself, and is marked `unexplained`; a cause found takes the mark away. "No cause known" is the mark still there
  when her rules have nothing more to say (linear logic has no "not").
- **L1 `lemma_carry`**: what her agency made her own to do (`propose`) is done (`doing`): nothing stops at "I would".
- **L2 `lemma_ask`, `lemma_agreed`, `lemma_declined`**: what is a person's to decide (`suggest`) is asked; their
  `yes` or `no` is the only thing waited for.
- **L3 `lemma_try_against`** (a `qui` link): a wish still unexplained when the stage is quiet: what works against
  it (`against`) is an idea of hers like any other, and her agency says whose it is to do.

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
   pushes it there): 21 of 31 reach `satisfied` by themselves, 7 to 18 firings. The other 10 are gaps in her
   rules, found by generating:
   - noise: her remedy proposes `pause` for what makes it (washing, cleaning, play), and the plan unit has no effect
     rule for `pause`: the deed goes out and nothing is imagined of it;
   - noise from a storm, humidity low, freshness high, noise low: nothing works against them and nothing is said;
   - a level is noticed by itself only where it is `amiss` (temperature, freshness low): L0 makes a wish ask why.
5. **When the world does not answer** (`04`: the airing runs, the reading stays low): the member is quiet, the wish
   open, nothing said. No rule sees "the remedy runs and the level is still off". Her pursuit's rounds do, and they
   need edges her host gives (`round`, `gained`); a lemma that makes a round of the member's own tick is the next one.
6. **Direction**: with heating going on and the temperature high the member begins cooling; with cooling going on
   and the temperature low it begins heating. Opposing won over ending what pushes it. A lemma or a weight is
   needed that prefers taking the cause away.

Not done: budget and patience as the member's own (they stand as taken up and are never counted down here); the
weights (the runs are sampled once, seed as the shell starts); a host that binds `doing` and `asks` to ports; any
comparison with her live loop on the same cases.
