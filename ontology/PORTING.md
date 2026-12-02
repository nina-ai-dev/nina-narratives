# Porting the remaining plugins and skills to the ontology

For nina-lead to carry out (the user, 2026-12-01: the coding is nina-lead's; claudia designs, reviews and helps
with what is hard). The kitchen (`plugins/kitchen`) is the worked example: copy its shape, not its content.

## What "ported" means, for one domain

1. **A bridge of its own**, `bridge.yaml`, beside the domain's `intent.yaml`, in the repository that owns the
   domain. It replaces that domain's entry in `ontology/skills.yaml`, which shrinks to nothing and is then deleted.
   - `concepts`: the domain's own notions, each with a SKOS match to one of her classes and its labels by language
     (the voice's words). An offer needs a concept that binds (exact or broad) to its class.
   - `offers`: each verb that is a deed on a class. Several verbs may be one deed (ALARM and SET are both
     `begin timer`): then each says the `where:` of the frame that tells them apart, so that her own proposal
     finds exactly one verb. Without it `ontolink` takes the first by name, which is wrong.
   - `own`: verbs that are no deed of hers (a question, a step inside a procedure), each marked `effects: state`.
     A verb that changes something outside is never `own`.
   - `reports`: what the domain's outcomes mean to her: edges, readings, at most one idea, `waits`.
   - `noted`, and for every deed on a device `confirms`: the reading that shows it happened. The host answers such
     a deed `sent` and calls `Confirmed` when that reading comes; without it nothing is noted.
   - `observes`: for each sensor port the domain reads, the quality, the sphere and the LEVEL (low or high) it is an
     observation of. This is what lets the world give `became` and `level_is` (RUNTIME 1.2).
   - `confirms: world | none` on each verb that touches a device; `default: true` on at most one verb per deed and
     class (the one her own proposal uses); `hers: false` where her proposal must not reach it. See the answers of
     2026-12-01 on the subject (steps/bridge-design-answers.md).
2. **No rule changes** in the domain unless a test shows one is needed. A domain's certified image must be the same
   before and after its bridge is added; where it is not, say why in the commit.
   - **Her own proposals' slots.** A report gives its payload under the shared names, and an offer takes it from
     them. Neither names the other's domain. There are two names, and a third needs a design:
     - `what`: the thing, in the words it came in. From the report: kitchen `lacking: frame: {what: item}`, read as
       shared name: the plugin's own name.
     - `of`: the class it is of. The LINK sets it from `wanted_for(S, _)` in the same conclusions as the proposal
       (S). No bridge can set it. With several `wanted_for`, or none, it is not set.
     The offer says how its own slots are filled, for HER proposals only (a person's request has its own slots):
     agenda `TODO: {deed: add, class: entry, takes: {summary: what}, fills: [{of: supply, list: shopping}]}`.
     - `takes`: slot: shared name. If that name is missing or empty, the proposal is NOT carried out, never with an
       empty or made-up value. It goes to `Say` as `cannot`, with why `no what`.
     - `fills`: the first entry whose `of` is the class, or one above it (food is a supply), gives its fixed slots.
       If none fits, the verb's own default stays (my_tasks).
     Install refuses a `takes` or `fills` slot that is not in the domain's intent.yaml, a shared name not listed
     here, and an `of` that is not a class.
3. **Checked**: `ontolink.ReadBridge` accepts it against the director's image; its traces pass; a joint check with
   the ontology passes (generalise `plugins/kitchen/joint.py` to take any bridge; do not copy it per plugin).
4. **Classes and rows it needs** go through the gate (`ontology/check.py gate`), one commit each, with a trace and
   a silent counterpart. Approve what is reasonable and consistent; ask the user about anything that lets Nina
   do more to the world than before.

## Order, and what is particular to each

| Order | Domain (owner) | Deeds | What is particular |
|---|---|---|---|
| 1 | lights (Home Assistant) | begin, end lighting | the simplest device: `sent` then `Confirmed` by the world's receipt for the command; it observes nothing (a lamp's power is not the room's light) |
| 2 | air (Home Assistant) | begin, end, set airing; begin, end heating | five verbs are `set airing`: `where:` on mode and part; it observes nothing of the rooms (comfort does); `draws(airing, outside)` makes it her remedy, so this is the first domain her proposals reach |
| 3 | comfort (Home Assistant) | none: reads | its ports ARE the qualities: it becomes mostly `observes`, and the first source of `became` |
| 4 | timers (persona) | begin, end timer | four verbs are `begin timer`; a timer started for a wait carries `for` and `wait` and ends in `WaitOver` |
| 5 | music (persona) | begin, end, raise, lower music | `noted` on a real playing state, not on the call; the taste port stays the domain's |
| 6 | media (Home Assistant) | begin, end, raise, lower, set viewing | IR keys are `set viewing` with no reading: say so, they can only be `sent` |
| 7 | glow (Home Assistant) | begin, end, set, raise, lower lighting | shares the class with lights: `where:` on the device kind, or a class of its own under lighting (a gate decision) |
| 8 | scenes (Home Assistant) | set scene | night and away change `part` and what `rest` is assumed to be: a report, `edges` for the world's register |
| 9 | agenda (Google) | add appointment, add entry, remove entry | remove is lasting (held and weighed); a calendar event is the source of `coming` and `ahead` |
| 10 | escalate, habits, temperament (persona) | begin task; replays; reads | habits replays an earlier request: the replayed request is asked as itself, through its own bridge |
| 11 | communication (its own repository) | to be designed | it has no domain yet: a design question for claudia before any code (who is a sender, what `tell` is, the security ontology the user announced) |

The glow bridge keeps its lighting offers for a person's requests. Nina's existing `her_glow` rule expresses
`tune mood` only when the light already follows her. The bridge can accept a confirmed report of that expression.
The current offer format binds proposals to intent verbs, and the glow has no mood-expression intent. The
director can propose `tune mood`, while the existing expression still enters the glow through `her_mood`.
Escalation requires a person's explicit goal. The communication bridge remains a [design decision](COMMUNICATION-BRIDGE.md).

The cognition's members (situations, commitments, attention, social, curiosity, self_model, persona) are not
plugins and are not ported here. Situations' type `source` onto the ontology's `origin` is a separate change.

## Done when

`skills.yaml` is gone; every domain of both compositions has a bridge `ReadBridge` accepts; no domain image changed
without a stated reason; each has traces and a joint check in `sitl/certify.sh`; the integration plan's levels 0
to 3 pass (INTEGRATION-TESTS.md).
