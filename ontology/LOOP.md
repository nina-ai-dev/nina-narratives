# The loop: her ontology between language and her domains

Status (2026-12-11): designed, and its first closed version is built in nina-live (`core/loop.go`, branch merged to
main the same day). It is NOT validated: two end-to-end tests against the real rules pass and one typed question was
answered on Pascal; nothing was measured on live turns. The next session tests it. The rules of this folder were not changed for it.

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
| Stand | ontology ↔ world | what was lifted stands for a while (a level 30 min, going on 2 h, coming 12 h, an end 2 h), written to her log and read back at start; an unanswered question stands too and is asked again | `loopWorld`, `loopSave`, `loopAsks` |
| Spread | within the ontology | one beat across influence, remedy, activity, evidence, agency, security, with all readings | her director, unchanged |
| Lower | ontology → domain | a deed on a class, routed by the bridges' offers to the one tool that carries it out | `loopRoute` |
| Render | ontology → language | the conclusions in words with their reasons; her own idea with its tool; what the rules cannot explain, handed back as the model's to find out | the tool's answer, a note of her own, one context line |

A request that names its deed ("turn the light on") still goes straight to its tool and is judged by the gate. The
loop is for everything else.

## Initiative

- **Pull**: a person speaks; the model lifts; the rules answer in the same turn.
- **Push**: the world changes (a level becomes high, low or fair). Her rules are told the edge and asked why it is
  so, and for any end a person wanted that is not reached. An idea of hers is said as a note with its reason: once
  in two hours for the same idea, kept while nobody is there or quiet is asked, said when somebody comes in.
- **Alert**: what a person must hear is said at once, whoever was asking, and again only after ten minutes.

Her own ideas are offered, never carried out by the loop. A person's yes is a request like any other and is judged
by the gate and the trust model (SECURITY.md: she asks only when nobody asked).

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
- **Her rules cannot start a search.** With nobody talking, an open question waits in her context for the next
  turn. A task of her own could look (the forecast, the calendar, the home's lines) and lift what it finds, but a
  task acts with the owner's authority, so it needs a way to be read-only first.
- **A domain's own advice went round the ontology** (fixed for the air's winter advice): a rule of a domain that
  advises a deed is a row of `provides.yaml` (`advice:`); when it fires her director is told `idea(D,K)`, her
  agency judges it, and she offers it once in the domain's own sentence with its verb. Every other advising rule
  of a domain still needs its row.
- **An end is checked only by a sensor.** When the level a person wanted is read here, the end is closed and her
  context says so. A quality nobody reads (light, noise, freshness) is never seen to be reached: its end lapses.

## The assumptions against what is built (2026-12-11)

| Assumption of the design | What the code does | The gap |
|---|---|---|
| The ontology is the waist: everything between language and the domains crosses as its statements | `consider` is one more tool beside the domains' tools | A side door. Raw world lines and the domains' narrations still reach the model directly, so its own association can go on beside her rules' answer |
| Only the semantic world has time | What stands is a store in the host (`loopState`), kept as snapshots in her log | A second, smaller world. The real one (beliefs, evidence, decay; `report`, `conclude`) is not used, so the domains' own rules and her planner never see what was said, and a word against a sensor is an `if`, not evidence |
| Metis and the task loop are peers: both write the world, Metis reads it again | Her tasks have the tool; her rules cannot start a task | The loop closes only through a person's turn |
| Initiative is hers (push) | Level edges, a running unit, one advising rule | It reaches as far as the tables: four carriers, one occurrence, one advice row |
| Correlation happens in the ontology, the domains report up | No rule changed; the host reads the conclusions by a list of names | A new kind of conclusion is invisible to the host until its code changes; most domains report nothing up |
| The ontology routes | Her own ideas are given the tool in words; the model makes the call and fills the slots | For requests the model still chooses the domain; the route table is a copy of the link's |
| Her own idea needs a person's yes | A note says "do nothing before they say yes" | It relies on the model obeying. The trust model has the protocol for exactly this (`confirm_asked(D,K,rules)`, the card, the lapse) and the loop does not use it |
| An end is reasoned about | `below(Q,M)` to her director: one function that drives the quality | Her planner (many steps, ways to choose from) is outside the loop |

What follows from it, in order: (1) what is said goes into the semantic world as a person's report and what her
rules conclude as a conclusion, and the host's store goes; (2) her own idea is a held question of her registry,
with its card; (3) an end goes to her planner; (4) an open question may start a task that only reads; (5) where
her rules have a reading, the model gets that and not the raw line; then (6) measure on real turns.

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
- Live, on Pascal, quiet hours respected: "it is stuffy", "we are about to cook" then "why is it so humid?",
  "I'd like it brighter", "a storm is coming"; a level edge by a sensor; a restart in between.
- Measure on her log (stream `ontology`, kinds `lift`, `level`, `joined`, `idea`, `said`, `stands`, `gap`): how many turns that
  state the world were lifted; how many conclusions reached a person; how many ideas had a tool; how often the
  rules had no cause.
