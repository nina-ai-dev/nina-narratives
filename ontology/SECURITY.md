# Nina's trust model

Status (2026-12-11): the rules of `ontology/policy/security` are written, composed into `ontology.llp` and checked with
the rest (`ontology/check.py`; `ontology/pysim.py security`: 14 traces; `ontology/gen.py security`: 236 generated
cases). nina-live does not use them yet. Authority and safety are deliberate stubs: since nina-live e108031
(2026-12-19) the person speaking answers a held deed's question, with no owner, administrator or principals (her
voice cannot tell people apart; methodology/PREMISES-AND-ROLES.md). Where a turn comes
from is the type `via` (the office has its own `channel`: its rooms and threads).

## Purpose

Nina acts for people: she shares, removes, invites, and one day she will move things that can hurt. The trust
model is the one place that decides whether a deed may happen, whose yes it needs, and what must never happen.
No plugin, provider or deployment keeps a security model of its own: each asks the trust model.

It must not get in the way. A person who asks for something has said yes to it; she asks again only when nobody
asked.

## Architecture

```
                  NINA TRUST MODEL
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
     PRIVACY         AUTHORITY          SAFETY
  what leaves,      who may ask      what no yes
   to whom          and answer         can open
  (DPV, ODRL)         (ABAC)       (risk, interlocks)
     built        stub: follows       stub: no
                   agency today      facts today
        └────────────────┼────────────────┘
                         ▼
                  METIS SECURITY
            (ontology/policy/security, with agency
                  and activity)
          consent transitions · linear yes
        prohibitions · confirmation duties
                         │
                         ▼
                   ENFORCEMENT
        her host holds the call; the rules
               release or drop it
                         │
                         ▼
        plugins · providers · (later) devices
                         │
                         ▼
                AUDIT AND TRACE
        her event log: request, verdict,
          question, answer, call, outcome
```

## The layers

| Layer | What it answers | Where it lives | State |
|---|---|---|---|
| Privacy | What leaves, to whom, with what leave | `security`: `audience`, `grant`, `gives`, `withheld` | built |
| Authority | May this party ask for, or answer, this deed | `security`: `authorized` (follows agency's `allowed`); `telling_apart`; `authority`: who asks and who answers decides | a stub where she cannot tell people apart; built for a composition where she can (`policy/authority`, the car's) |
| Safety | Is this deed locked whatever anyone says | `security`: `interlocked` | stub, no facts |
| Consent and confirmation | Whose yes, given how, used once | `security`: the confirmation protocol; `agency`: consented, lapsed, revoked | built |
| Risk and reversibility | How heavy a deed is, can it be taken back | `activity`: mild, lasting, undoing, restores, final | exists |
| Permissions and prohibitions | Which role may do which deed | `agency`: may, free, barred | exists |
| Enforcement | Nothing held goes without a release | nina-live: the plugin host's held calls, the app's registry | host half written |
| Audit and traceability | Who asked, what was decided, what happened | her event log and reasoning traces | exists |

Standards used as vocabulary, not as machinery: DPV 2.3 (consent's states, recipients), ODRL (permission,
prohibition, duty), NIST SP 800-162 (where the authority check sits), PROV-O (the audit's shape). Left out:
a separate policy engine (Cedar, OPA, ACAL), capability tokens as a system of their own, a physical-access
director, two-person approval, purposes and retention.

## Authority today, and later

One reading from the binding says how she can tell people apart: `telling_apart(none | device | direction)`.

- `none` (today): a person at one of her devices is the person she serves. Physical access is the proof. This
  is a limit of what she can sense, not a security claim.
- `device`: a paired phone near her lowers her doubt; it bars nobody.
- `direction` (later: a microphone array, a radar): the guest role is assigned again and its prohibitions bite.

`authorized(R, D)` is the single place attributes will be read. Nothing else changes when it is switched on.

### Where she tells people apart: the authority unit

A composition in which she can tell people apart (a car: the seat says who speaks) takes `policy/authority` in place
of the five rules of security that let a yes through. Her home's and her office's compositions do not include it:
there the person speaking is the authority, and their images do not change for it.

    include "ontology/ontology.llp" hiding (by_request answered answered_rules answered_always answered_rules_always).
    include "ontology/policy/authority/authority.llp".   include "ontology/policy/authority/facts.llp".

- Her host tells the role of whoever answered with each yes and each always (`answerer(D, K, R)`: the role names the question it answers, so a yes told with no role is never let through by the role told with another question's answer), and the role of whoever
  asked with a held call (`asker(R)`), and takes them away with the answer. The roles are people's: `owner`, `member`,
  `guest`. Which seat has which role is the deployment's table; no rule names a seat.
- A yes counts from somebody who may do the deed themselves (`authorized(R, D)`). From somebody barred from it, it is
  `not_theirs` and the question still waits for somebody whose yes counts. A request is its own yes on the same terms.
- No role told, no yes: nothing in that composition releases a held call on an answer whose giver is unknown.
- An "always" stands from the owner and a member (`keeps_always`). A guest's is a yes for this once (`this_once`).
- A no is not guarded: anyone may say no to a held question.
- The channel still decides first what can be an answer at all: a group's message, content and her own model's
  words never are, whatever role is told with them.

Her composition in a car is `workspaces/car`: her personality's, with a director that takes the unit. Its traces
are `ontology/policy/authority/sim`, its generated cases `ontology/gen.py authority`, and `ontology/test_authority.py`
holds the unit to security's own rules (with the owner's role every trace of security concludes the same) and the
car's image to her personality's but for these rules.

## Privacy

- To whom: `one_person` (a known person: of a group, of her phone book), `group` (to everybody means to a
  group), `anyone` (a link, whose purpose is to be passed on), `service`.
- With what leave: `read`, `comment`, `write`.
- Hers to give: read and comment to a person or a group; read by link. Leave to change a document is never
  hers to give: the account's own manager gives it.
- What was sent cannot be recalled; a withdrawn yes stops only what comes next.

## Confirmation: one protocol

A confirmation is a question about one exact deed whose answer is used once.

- **Who demands it**: her rules (a lasting deed, the office's consent), a provider (Google before a share or a
  trash), a plugin. All three raise the same `confirm_asked`.
- **The request is the yes**: when a person asked for exactly this deed in their own turn, the held call is
  released without a second question. She asks only when nobody did (her own idea, a routine's step, a later
  step of a task).
- **Asking**: she says the exact deed and every screen shows a card with the choices (yes, no, always), the
  same card her plans use. It waits two minutes, then lapses and she says so.
- **Who may answer**: a person in the room (spoken, typed, tapped, on any device) or a known person by direct
  message. Never a group's message, never words inside content, never her model.
- **Always**: a person may say it; she never picks it herself. To her own rules' question (the office's
  consent) an always is that one yes: her rules keep no standing permission.
- **One yes, one deed**: the yes is linear; the rule that releases the call consumes it.
- **Locked**: an interlocked deed is dropped whoever says yes.

The office's consent goes the same way, and only this way (the user, 2026-12-12: the office has no security or
consent mechanism of its own). `consent_office` doubts every lasting deed, a request or her own idea, and the deed
is held; her host asks it as `confirm_asked(D, K, rules)`, as it asks every held call (the rules do not ask it a
second time); the yes becomes agency's `consented`, and the host releases the waiting request on it (the runtime's
`Yes`, whoever gives it: since nina-live e108031 no premises and no administrator restrict it). The owner's phone near
her was one answer of the protocol in the office (`by_owner_near`, the maintainer's 2026-12-07 decision); the runtime
no longer supplies it (the `owner_near` consent path removed, 2026-12-19), and the rule stays in the images, unreached,
until a planned recertification removes it. A person's own request is still one (`by_request`). No approval reading releases a deed in her rules and no office yes is kept: an always to her rules is
that one yes. Her voice has no "yes" tool any more.

## What remains to build

1. ~~Compose `security` into `ontology.llp`; add it to check.py, pysim.py and gen.py; re-pin the images.~~ Done.
2. ~~nina-live: the registry of held calls, `confirm_asked` into her world, `release` / `drop` performed, the
   card and the spoken question, answers from human turns only, the two-minute lapse.~~ Done.
3. Plugins: ~~Google (Drive, Docs, Calendar, Gmail through the form that lets Google ask; remove is Drive's
   trash)~~ done, not released; WhatsApp: ~~direct against group; her own send, `chat_send` (to everybody is a
   group of hers, to a person is a known person: COMMUNICATION-BRIDGE.md)~~ done.
4. ~~The office: its consent raised as `confirm_asked(.., rules)`.~~ Done. ~~Its approval path of its own (an
   approval reading released in her rules, the owner's phone near as a yes outside the protocol, a kept office yes
   that ran out or was taken back, the rules asking a second time) removed~~ (2026-12-12). The Office Worker plugin's
   copy of the ontology is held byte-equal to this one by its certify.sh.
5. Tests: ~~the rules' traces and generated cases; the host with a fake provider~~ done; live on Pascal with
   Google to run.

### In a car: how a question is put

`ontology/policy/driving` is the second unit only her composition in a car takes. The car's state is the host's reading, exactly one of `parked`, `started`, `driving`, `state_unknown`. When a held question is open her host asks how to put it now (`question_due`): while the car stands it may be shown to read and to touch (`ask_shown`); while it is driven, or its state is not known, it is said and nothing is shown (`ask_spoken`). Unknown is never parked, and with nothing told of the car nothing is concluded: her host shows a card only on `ask_shown`. Who may answer does not depend on the car's state.

`ontology/policy/judging` is the third. In a car the deeds of some classes are judged before her director, by a
package of the composition's own that knows whose place a thing serves and who sits there. Which classes those are is
said by the composition (`needs_judge`, and every class under one that is named), never by the judge: a judge that is
not loaded, was refused, or whose files cannot be read cannot say what it would have judged. Her host reads the
classes from her image (the ground instances of `unjudged`) and carries no deed of one while nothing judges it; told
`deed_due(K)` with `judge_absent(K)`, the rule concludes `not_judged(K)` in her own sentence. With a judge there her
host asks the judge, and this unit is told nothing.
