# The loop: her ontology between language and her domains

Status (2026-12-11, evening): built in nina-live (`core/loop.go`, on main) and changed twice the same day: first
closed as a loop that offers, then, on the maintainer's word (the aim is an intelligence that acts with reasons, not
a polite switchboard), rebuilt so that she does what is hers to do. It is NOT validated: its own tests pass against
the real rules and the first cases passed on a localhost voice; nothing was measured on live turns. The rules of
this folder were not changed for it; one table was (`provides.yaml`: `advice:`, `occurrences:`).

Since the afternoon of the same day the recursion is her rules' own (`ontology/behavior/pursuit`, composed) and its body is
her agent loop; relative words, nameless members and her model's graded suppositions widen the port. See the two
sections "The recursion: a pursuit" and "Open words, closed ports": accepted design, built, not validated live.

## Purpose

Nina has two reasoners. The language model understands what a person says; her rules (Metis) know what is so,
what stands against what, and what may be done. Before this design they met at one narrow point: the model chose a
domain's tool, and her ontology answered one question about one deed (may it go). Everything a person says that is
not a deed (how things are, what they want, what is going on, what is coming) stayed with the model, and everything
her rules could conclude by themselves stopped at a log entry.

The loop makes her ontology the waist of an hourglass. Language comes in above, the domains act below, and
everything that crosses from one to the other crosses as statements of the ontology. Cross-domain reasoning then
happens in one place, with reasons, and it is remembered.

## The recursion

```
        a person's turn                the world changes
              │                              │
              ▼                              ▼
   LLM (voice, or a task's loop)        sensors, plugins
              │ lift                         │ feed
              ▼                              ▼
        ┌───────────────────────────────────────────┐
        │              SEMANTIC WORLD               │
        │  readings · what was said and stands ·    │◄──────────┐
        │  ends wanted · what goes on · what comes  │           │
        └───────────────────────────────────────────┘           │
              │ every question carries all of it                │
              ▼                                                 │
        ┌───────────────────────────────────────────┐           │
        │            ONTOLOGY (director)            │           │
        │  spread: cause · carried in · clash ·     │           │
        │  foreseen · at risk · the deed that helps │           │
        └───────────────────────────────────────────┘           │
              │ lower: deed on a class → the one tool           │
              ▼                                                 │
           domains and plugins ── outcome, report ──────────────┤
              │ render                                          │
              ▼                                                 │
   LLM: the answer with its reasons, her own idea               │
              │                                                 │
              └── what it finds out is lifted again ────────────┘
```

Only the semantic world has time. Her director answers one beat and forgets (all but what is going on); the model
forgets between turns. What makes the loop a recursion is that every conclusion and every statement goes back into
the world and is a reading of every later question. Time lives there, and nowhere else.

## The five movements

| Movement | From → to | What crosses | Built as |
|---|---|---|---|
| Lift | language → ontology | a statement, never a deed: `level_is(Q,S,L)` and `became` (it is so), `below(Q,M)` (an end), `why(Q,L)` (a question), `at(C,S)` and `joined` (going on), `coming(C)` and `ahead` (foretold) | the tool `consider`, for her voice and her tasks |
| Stand | ontology ↔ world | what was lifted is kept in her semantic world as the word of who said it (a person, or her own search) about the entry `place_here`, with the turn and its end (a level 30 min, going on 2 h, coming 12 h, an end 2 h): `World.Tell`, as what a person says of somebody is. It is in her log and rebuilt with the world. An unanswered question stands too and is asked again | `loopTellAs`, `loopStanding`, `loopWorld`, `loopAsks` |
| Spread | within the ontology | one beat across influence, remedy, activity, evidence, agency, security, with all readings | her director, unchanged |
| Lower | ontology → domain | her agency says whose the deed is. Hers (`propose`): her link carries it out at once by the member that offers it, whose own rules still decide (`ontolink` `Tell`). A person's (`suggest`): her one confirmation question, with its card; the yes carries it out. An end one deed does not reach: her planner, for the whole way | `loopTold`, `loopAskPerson`, `loopPlan` |
| Render | ontology → language | the conclusions in words with their reasons; what she did and why; what she asks; what the rules cannot explain, handed back to be found out | the tool's answer, a note of her own, one context line |

A request that names its deed ("turn the light on") still goes straight to its tool. That is not a way round the
ontology: her director judges every such request with the same readings, in one hop, and nothing is gained by a
second one. What was a way round it, and why, is in "The side door" below.

## Initiative

She acts. Her agency already says which idea is which, and that decides it, not the host:

- **Hers to do** (`propose`: a mild deed, easily taken back). Done at once by her link, then said with its reason
  ("it turned cold outside and the ventilation was bringing it in: I switched winter mode on"). In a person's turn
  for anything they say of the place except a question (a question is no ground to act). By herself when the world
  changes (a level's edge, something begun, a domain's advice, her own search's finding), unless quiet is asked:
  then it waits as an idea and is said when the quiet is over. What she did while nobody was there is kept and
  said when somebody comes in.
- **A person's to decide** (`suggest`). A held question of her trust model (SECURITY.md: `confirm_asked(D,K,rules)`,
  the card on her screens, a yes from any device, the lapse). The yes carries it out. Nobody there, or quiet: it is
  kept in words and offered when somebody comes.
- **Which one?** Where her link cannot tell which verb or which thing is meant, nothing is guessed: she says what
  she would do and asks which.
- **Not against a person.** A domain's advice she carried out and that is advised again within two hours was taken
  back by somebody: she offers it then, and does not do it again.
- **Alert**: what a person must hear is said at once, whoever was asking, and again only after ten minutes.
- **Her own search.** A why her rules cannot answer, with nobody there to ask, starts one of her tasks. It is
  started with the force of a question, so her agency leaves every deed it would name: it can read and nothing
  else. What it finds it says with `consider`, as her search's word, and her rules ask themselves again. This is
  the recursion with nobody in it: rules → task → world → rules. One search a question, at most one in ten minutes.

## What the lift cannot do

It adds what is so. It cannot say who asks, who consented, that somebody is near, or that anything is allowed:
those readings are not in its vocabulary, which is read from this folder (the qualities, levels and spheres of
`qualities/facts.llp`, the occurrences of `classes/facts.llp`). So a model that lifts wrongly can make her more
careful or make her offer something useless; it cannot open a deed.

What is said can add a trouble and never take a read one away: a person's word about a level stands in the place
of a sensor's fair or unknown reading, and is refused against a read high or low (the answer says the home reads
otherwise; the contradiction is the model's to say).

## What the unexplained does

When her rules know no cause, the answer says so and names what would help: what is going on, what is coming. The
question then stands (as long as its level does) and her rules ask it again, by themselves, with every statement
that is said or read after it. So "it is humid" (no cause known), then "we are cooking", is answered at the
second statement: the humidity is high because of the cooking. This is what closes the recursion: the rules'
question drives the model's search, the search's result is a statement, and the statement re-opens the question.

What the vocabulary cannot say (`what: other`, in the person's words) is recorded in her log (stream `ontology`,
kind `gap`) and answered plainly. Those records are the list of what the ontology must learn next.

## Self-review (2026-12-11, from the source, before any live data)

Fixed the same day:

- An unanswered `why` was dropped; it stands now and is asked again with what is new (above).
- A word about a level could hide a sensor's later high or low for half an hour; a read high or low now stands
  against a word said before it or after it.
- What the model could not express was lost; it is recorded as a gap.
- The reading `at(C, here)` had no source at all (step 2 below).

Open, and why it matters:

- **The lift is a tool the model chooses to call.** Nothing makes it call `consider` before a device's tool. The
  measure is coverage: of the turns that state the world or a wish, how many were lifted. If it is low, the gate
  should refuse a domain's tool for a turn that names no device and no deed, and say "consider first".
- **Words are written twice.** The answer's sentences are templates in the host; every rule already has its own
  sentence (`%%`). A question's answer returns atoms and not the rules that fired, so the host cannot use them.
- **Time is in the host.** How long a statement stands (30 min, 2 h, 12 h) is a constant in Go. It is knowledge
  about the world and belongs here, as facts.
- **Routing is a second copy.** The link finds who offers a deed (`offering`), unexported; the host keeps its own
  table of the same offers and does not fill a verb's slots (which unit, which room): the model does.
- ~~Her rules cannot start a search.~~ They can (Initiative, her own search): a task started as a question reads
  and does nothing else. Open: a tool of a task that is no deed in her ontology (her memory, her screen's stage)
  is not held by this.
- **A domain's own advice went round the ontology** (fixed for the air's winter advice): a rule of a domain that
  advises a deed is a row of `provides.yaml` (`advice:`); when it fires her director is told `idea(D,K)`, her
  agency judges it, and she offers it once in the domain's own sentence with its verb. Every other advising rule
  of a domain still needs its row.
- **An end is checked only by a sensor.** When the level a person wanted is read here, the end is closed and her
  context says so. A quality nobody reads (light, noise, freshness) is never seen to be reached: its end lapses.

## The assumptions against what is built (2026-12-11)

The first version was reviewed against the design's own assumptions. What was found, and what became of it:

| Assumption of the design | What the first version did | Now |
|---|---|---|
| The ontology is the waist | `consider` was one more tool, outside the dialogue gate | It passes the gate like a request (a person's turn, their words, the turn's force, once, journaled). Raw lines still reach the model beside her rules' readings: open |
| Only the semantic world has time | What stood was a store in the host with snapshots | It is the semantic world's own statements about `place_here`. Her rules' conclusions and her open questions are still the host's: open |
| Metis and the task loop are peers | Her rules could not start a task | An unanswered why starts a task that only reads; its findings come back as statements |
| Initiative is hers | She offered everything in words | She does what is hers, asks for what is a person's, with the registry and its card |
| The ontology routes | The host named the tool in words, the model made the call | Her link picks the member and the verb for what she does herself; a domain's advice says which verb it means in the bridge's own terms (`where:`). The host's table is left for words and for the card's call |
| An end is reasoned about | One function from her director | Her planner is asked for the whole way when one deed does not reach it, and plans from what was said too |
| Correlation happens in the ontology, the domains report up | No rule changed | Unchanged: most domains still report nothing up. This is rules work (below, steps 1 to 3) |

### The side door

The first version sat beside the existing paths. Asked whether that was architecture or caution: mostly caution.
One part is architecture and stays: a request that names its deed is judged by her director in one hop. The rest
was a way of not touching what worked: the lift outside the gate, a store beside the world, ideas as words for the
model to act on, a routing table beside her link's. Those four are gone or reduced (the table above). Two remain,
and they are not caution: the model decides whether to lift at all (there is one interpreter of language, and it
is the model; the measure is coverage, below), and the model still reads raw lines beside her rules' readings.

## The recursion: a pursuit (`ontology/behavior/pursuit`)

Status (2026-12-11, afternoon): the design is accepted by the maintainer and built in one pass. The rules are
composed into `ontology.llp` (metispy 0.2.0 at 9380255: `ontology/pysim.py pursuit`, 15 traces, 3 seeds each;
`ontology/gen.py pursuit`, 326 generated cases against an oracle of its own). Her host uses them
(nina-live `core/pursuit.go`, `tasks.Config.Round`). **NOT validated on a live turn**: the host side is compiled
and its tests are claudia's; expect bugs in the wiring, not in the shape.

```
  the voice (Live API): speech only        opens a pursuit, speaks its result
        │ consider                               ▲
        ▼                                        │
  ┌──────────────────────── one pursuit ─────────────────────────┐
  │                                                              │
  │   Metis (her rules)  ── verdict ──▶  pi-core task (her task  │
  │   base case, budget,                 model): looks, tries,   │
  │   progress, consent  ◀── round ───   asks: ONE STEP          │
  │          ▲                                  │                │
  │          │ readings          what crossed the port           │
  │          └──────── semantic world ◀─────────┘                │
  │             (what is said, read, supposed; the               │
  │              pursuit's own state; every number)              │
  └──────────────────────────────────────────────────────────────┘
        │ satisfied · given up (spent, stuck)
        ▼
   her domains (a deed, carried or asked) · the voice (what to say)
```

The recursion is the whole ring, not her rules alone. Her rules reach their end at once and learn nothing new;
the only place new input comes from is the body: one step of her task model (pi-core calling the Flash model), a
thing a person says, a level read anew. So:

- **One pursuit is the first input** (a wish, a question) and nothing else. The base case is that input
  satisfied, and it is read, not judged: the level wanted is the level here; a cause is known.
- **One round is one step of her agent loop** (or one thing a person said that bears on it, or one level read
  anew). After each step her host tells `round` with what the step brought, and her rules' verdict is steered
  into the task before its next request (`tasks.Config.Round`, the agent's `FinishTurn`).
- **A step counts only if it crosses the port.** What it brought is what changed in the semantic world since the
  round before: the level moved, a deed of hers was done, something was told (`consider`), a person was asked. A
  finding the model keeps to itself is no progress. This is why a narrow vocabulary starves the recursion, and
  why the open words below belong to it.
- **Her rules' budget is the task's limit**, not the runner's flat count of turns (a wish eight rounds, a
  question six; a question raised inside a wish gets three of the wish's). The patience (two) is given back whole
  by a round that brought something and loses one by a round that brought nothing.
- **The voice is outside.** The Live API hears and speaks; it opens a pursuit (`consider`) and says its result.

| Rule | When | Concludes | Trace |
|---|---|---|---|
| `take_up` | `pursue(A,Q,L)` | `pursuing`, `budget`, `patience` | 01 |
| `reached` | a wish, and `level_is(Q,here,L)` | `satisfied`; its budget and patience go with it (`settle`) | 02, 03 |
| `explained`, `explained_far` | a question, and a `cause` or `carried` in the same beat | `satisfied` | 08 |
| `raise_question` | `raise(P,M,Q,L)` with the wish just taken up | a question of its own (three), the wish three less, `serves` | 10 |
| `asked_a_person` | a round with `gained(.., asked)` | `awaits`: nothing counted | 09 |
| `saw`, then `progress` | a round with a gain that `counts`, budget left | `go_on`, budget one less, patience whole | 04 |
| `no_progress` | a round with nothing gained | `go_on`, budget and patience one less | 05 |
| `stuck` | a round with nothing gained, patience zero | `given_up(.., stuck)` | 06 |
| `spent` | a round, budget zero | `given_up(.., spent)` | 07 |
| `wish_right`, `wish_look` | `wish(Q)`: the member is to find the ways | the wish taken up, `why` asked by itself | 21 |
| `way_wait` (the tie), `way_carry`, `way_ask` | an idea her agency made an act, for an open wish with no way out | `waits_on(Q,D,K)`; a mild deed `doing`, a lasting one `asks` | 21 |
| `way_back`, `world_round` | `done(D,K)` and the wish still open | the member's own round, judged as any; the way `closed` for that wish | 23 |
| `way_again`, `no_way` | go on with no way out | her remedy rules look again; none left: `given_up(.., stuck)` at once | 23 |
| `way_agreed`, `way_declined`, `way_refused` | `chosen(D,K,Q,L)`, `declined(D,K)` | the deed goes out; or that way is closed, nothing counted | (experiment: evaluation/loop/member) |

**The unit is normalised (2026-12-14, subject rules-run-on).** The budget and the patience are one token each,
counted in place: a verdict takes the token and gives it back changed (`budget_now`, `patience_now` are gone, and
`raise_question` is one rule). A round has two sources: her model's (`round`, `gained`) and the member's own (the
world answered a deed that was out for a wish). A wish given as `wish(Q)` generates, ties, asks and closes its
ways in her rules; given as `pursue(wish, ..)` it is carried by her model as before. The second form is for a
director that keeps its state between beats (plan steps 1 and 3); until then:

**State is the semantic world's.** Her director keeps nothing between beats. The pursuit is statements about the
place by "her rules" (`pursuit_<aim>_<quality>`, `budget_…`, `patience_…`, `awaits_…`, `asker_…`,
`serves_<quality>`), kept in her log, rebuilt with the world, ended by the world's time. They are told as readings
in every beat of the loop, so the base case is seen wherever the level or the cause shows up.

### Consent inside the loop

1. **The first input is a yes to the end, never to the means.** "I want it less humid" does not approve opening
   a window.
2. **Every deed passes her gate on its own.** What her rules propose in a beat goes the way every idea of hers
   goes: a mild deed is done, a lasting one is asked with the card (`confirm_asked`), a locked one is dropped.
3. **A task her rules started reads only** (`tasks.WithReading`, the force of a question): it has no tool her
   rules are not asked about, and every deed it would name is left.
4. **Waiting for a person is neither progress nor a wasted round** (`awaits`): the budget is not spent while a
   card is open, and the task is told not to ask again nor to tell the person to do it themselves.
5. **The budget bounds what she does alone.** Spent or stuck, she stops and says what she knows; a wish given up
   is said to the person who wished it.
6. **A person's word ends it**: "that's enough" satisfies the wish; `over` takes it back.
7. **Her model's judgement moves no lasting deed** (below, supposed facts): no card is raised on a guess.

### What her host does (nina-live)

| When | Host |
|---|---|
| a wish is lifted (`consider` what=wanted) | her rules' own step as before (cause, idea, planner); then `pursue(wish,Q,L)`, with `raise` when nothing explained how it is |
| a question nobody can answer (a person's why, or a level read with no cause) | `pursue(question,Q,L)`; taken up, one of her tasks looks, reading only |
| each step of that task | `round` + what it brought → verdict steered in: goes on (steps left), brought nothing (try another way), waits, or close with one line; a task that goes on after its close is stopped |
| a person says what is so, goes on or is coming | a round (`learned`) of every pursuit no task is the body of |
| a level read anew here | a round of the wish for that quality; as wanted, `reached` |
| `satisfied`, `given_up` | the statements taken back; her context says what came of it; a wish given up is a note of her own; a question that served a wish gives the wish a round (`learned`) |

Open (known, not built): an **acting** task as the body of a wish (her task model trying means under her own
role) waits until the path "a task's deed judged as her own idea" is tested; today a wish's means are her rules'
ideas, her planner, and the question raised for it. The numeric trend ("moved toward the goal" between two levels)
is not read: a round's `moved` is a change of level. The ten minutes between two searches still stand in the host.
A cost that is not one for every round; a request with several steps as a third aim.

## Open words, closed ports

Language is open; a logic's types and predicates are closed, and Metis takes no number: every port is a
category. The port was narrow: six qualities at three levels in three spheres, and a list of occurrences. What is
built now, and what is not:

| | What | State |
|---|---|---|
| 1 | **Words ride along.** The person's own word for an occurrence is kept beside it in the world (`called_<class>`) and used when she speaks: `cooking` to her rules, "the sourdough" in her answer | built (`consider` called) |
| 2 | **Relative words are a direction, never a level**: more, less, enough (`toward(Q,B)`). Her rules say what it means from what is read: more of what reads fair says *to this person it is low* (`felt`), and the wish is for fair. The world says the level again as it is for them (it requantizes); her rules see only the category | rules and host built; the sensor's own bands do not move yet (`shift_<quality>` is recorded for it) |
| 3 | A few more families beside qualities: state, whereabouts, time, amount | not built |
| 4 | **Nameless members.** `unnamed_a`, `unnamed_b`, `unnamed_c` under `occurrence`: what no class covers ("the dog barking") is bound to a free one for as long as it stands | built |
| 5 | **Supposed facts: the model's judgement, bounded.** Her model may say that an occurrence drives a quality (`supposed(C,Q,L)`, kept with its source "her model" and its end). Her rules explain with it (`supposed_local`, `supposed_far`: `cause` and `judged`) and their wants follow, so a mild deed may come of it. A lasting one never: no person is asked on a guess | built; the bound is her rules' (`not_on_a_guess`: a lasting idea whose reason is the quality guessed becomes `guessed`, held back and said as what she thinks; the host keeps its own check only for older images). The overflow was metis-lang #3, fixed in metisc bd823af |
| 6 | **Grades.** An explanation that rests on her model's judgement says so (`judged`); a level that is a person's word and not read says so | built for causes and levels; not for every conclusion |
| 7 | **Growth with approval.** A supposition that comes back uncontradicted, a nameless binding, a gap: candidates for the metis-loop gates and a person | not built: the records are in her log (kinds `unnamed`, `gap`, statements `supposed_*`) |

| Rule | When | Concludes | Trace |
|---|---|---|---|
| `relative` | more or less of what reads fair | `felt(Q,M)`: to them it is low, or high | 11 |
| `relative_read` | more of what reads low, less of what reads high | `pursue(wish,Q,fair)` | 12 |
| `relative_beyond` | more of what reads high already, less of what reads low | `beyond(Q,L)`: she says how it reads and asks | 13 |
| `enough` | enough, while a wish is pursued | `satisfied`, `felt(Q,fair)` | 14 |
| `supposed_local`, `supposed_far` | a why, the occurrence going on, and her model's judgement of it | `cause`, `judged`, the wants | 15 |

Limits to know: three nameless members; a wrong supposition gives a wrong explanation, bounded by its grade, its
end (six hours) and the bound on lasting deeds; the types stay closed: this is a wider port into a closed world,
not open-world reasoning.

## Not built yet (the next steps, in order)

1. **The rules' gaps the loop will show.** With the loop closed, a missing correlation is one fact or one rule
   here, not a prompt. Known: a function that draws from a sphere whose level turned bad (the ventilation and the
   cold outside: today a rule inside the air domain); an occurrence said to go on is not `going` to activity.
2. **Nobody says what goes on (found 2026-12-11, the root of "no cross-domain conclusion").** The influence
   rules ask for the reading `at(C, here)`; no rule makes it from `going(C)`, and no host gave it. The host gives
   it now for what her director holds as begun (`loopGoingRead`), and a newly begun occurrence beside another is
   told as `joined`. But every domain's bridge has `noted: {}`: no domain notes what it begins (the music's says
   why: a done verb is no proof that music plays), so her director holds nothing as going. A member's own state
   tells it instead where it has a level for it (`provides.yaml`, `occurrences:`): today the air (a unit that
   runs is airing going on). The music and the lights need such a level first.
3. **Domains up.** What a domain's own rules conclude (a station failed, the air's advice) reaches the ontology
   only where a bridge has `reports:`/`noted:`. Every domain conclusion that is about the world should be an edge.
4. **Deterministic lifts.** The forecast, the calendar and presence are read by code; their statements should be
   lifted by a table in `provides.yaml` (as levels are), not by the model remembering to.
5. **Requests by deed.** A request could name the deed and the class and be routed by the same offers, so the
   model never chooses a domain. Today only her own ideas are routed.
6. **The director's memory.** What stands is kept by the host. A cause or a risk that lasts should be a fact of
   the rules, with its own end, so that they can reason about how long.

## Candidates for step 1 (NOT validated: not compiled, no trace, no generated case)

Written here so the next session starts from something concrete; none of it is in the rules.

- `remedy/facts.llp`: the ventilation's winter mode as a shield, `shields(set, airing, temperature, outside)`.
  With the existing `through` and `by_shutting` rules this alone would answer "it is cold here" with "it is cold
  outside too and comes in; set the airing", routed to the air domain's own verb. Open: `set` is one deed for
  several of the air's verbs, so the bridge must say which verb is the default for her own proposals.
- `influence`: a function going on that draws from a sphere whose level just turned bad, before it is felt here:
  `became(Q, S, L)` with `going(K)`, `draws(K, S)`, `carries(Q, S, here)` and something here that minds `Q` at `L`
  concludes `foreseen`. This is the air domain's `cold_advice` said once for every function and quality.
- `activity`: an occurrence a person says is going on (`at(C, here)` standing) should count as `going(C)` for the
  rules that ask what is going on, with its end when it is said to be over.

## How to test it (next session)

- Rules: traces per movement in `ontology/*/sim` already cover spread; add traces for the lifted statements.
- Host: `core/loop_test.go` (said, stands, answered across units, over; a control for a quality that does not exist).
- She acts: "I'd like it brighter" switches a light with no yes, and she says so; a `suggest` opens the card and
  a yes carries it; the air's advice is done once and offered the second time; nothing is done while quiet is
  asked; nothing is done twice; no card opens with nobody there.
- Her own search: a sensor reads humidity high with nothing going on: a quiet task starts (log kinds `search`,
  `searched`), changes nothing, and what it lifts is kept as "her search".
- Live, on Pascal, quiet hours respected: "it is stuffy", "we are about to cook" then "why is it so humid?",
  "I'd like it brighter", "a storm is coming"; a level edge by a sensor; a restart in between.
- Measure on her log (stream `ontology`, kinds `lift`, `level`, `joined`, `idea`, `said`, `advice`, `search`, `searched`, `planned`, `reached`, `gap`): how many turns that
  state the world were lifted; how many conclusions reached a person; how many ideas had a tool; how often the
  rules had no cause.
