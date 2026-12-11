# The loop: her ontology between language and her domains

Status (2026-12-11, evening): built in nina-live (`core/loop.go`, on main) and changed twice the same day: first
closed as a loop that offers, then, on the maintainer's word (the aim is an intelligence that acts with reasons, not
a polite switchboard), rebuilt so that she does what is hers to do. It is NOT validated: its own tests pass against
the real rules and the first cases passed on a localhost voice; nothing was measured on live turns. The rules of
this folder were not changed for it; one table was (`provides.yaml`: `advice:`, `occurrences:`).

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
