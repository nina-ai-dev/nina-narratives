# What the persona implies

The persona composition shares these packages with the home. This inventory reads the persona programs and
bridges at G5 `c1f467d` and records the G6 bridge entries. The Volume I sources include Book IV
`0f1ca63`, Book III `66d08c1`, Book I `a9e54f1`, and Book V `e3336e8`. A yes in the ontology column
means that the named concept is already available. Occurrences, readings and completed deeds carry
different evidence.

## Timers

| Rules | Implied deed, class or reading | In the ontology | Bridge entry | Gap |
|---|---|---|---|---|
| `set`, `every_set`, `remind_set` | `begin timer`; countdown, calendar recurrence, and a reminder triggered by a mode | Yes for the deed and class | SET, ALARM, REPEAT, REMIND; `started`, `armed` | Slot, interval, trigger and recurrence are in the timer host. |
| `set_full`, `every_full`, `remind_full` | Admission may fail for lack of a slot | `held` and refusal have distinct meanings; capacity is local | The offers' refusal outcome | A missing slot supplies no evidence that a timer began. |
| `ring`, `ring_every`, `due_gone` | A timer occurrence ends, a recurring schedule survives, a cancelled occurrence may still have a due event | `end timer`, `over_for` and `going`; schedule identity is absent | `rang` report | The ring alone cannot identify the waiting procedure or whether the whole schedule ended. |
| `arm`, `remind` | A reminder waits for a mode change, then its occurrence is due | `coming`, `ahead`, `over_for` describe temporal context | `armed` and `rang` | A mode trigger differs from a deadline or an interval. |
| `cancel_all`, `cancel`, `cancel_every`, `cancel_reminder`, `cancel_ready` | `end timer`, possibly for multiple schedules | Yes for the deed and class | CANCEL; `cancelled` reports a slot | Class counts need paired per-slot receipts before noting starts or ends. |
| `query` | Read current timers | `going` can describe a class | QUERY is local state | The list and remaining times belong to the timer host. |
| `restore`, `restore_reminder`, `restore_every` | Restore a recorded schedule | `going` can describe the restored class | `kept` report | A restoration needs a checkpoint and timer identity to distinguish an existing occurrence from a new one. |

## Music and taste

| Rules | Implied deed, class or reading | In the ontology | Bridge entry | Gap |
|---|---|---|---|---|
| `play`, `switch`, `something`, `something_new`, `something_else`, `something_new_one` | Start music or change the selection; taste is scoped by daypart | `begin music` and `set music`; dayparts exist | PLAY and SOMETHING ask about `begin music`; `engage` carries the offered selection | Switching a playing selection needs separate semantics from starting playback. |
| `again`, `again_on`, `off`, `off_none` | The last selection for this part of the day; `end music` | Deed and class only | AGAIN and STOP; `release` | Past choice needs source, time and a current playback reading. |
| `up`, `down`, `vol_none`, `vol_none2`, `duck`, `unduck`, `unduck_idle` | `raise music`, `lower music`, and volume adjusted briefly for the floor | Deeds exist; `noise` is a quality | LOUDER and QUIETER | A transient conversation duck needs host-owned volume state and its previous value. |
| `yield`, `yield_none`, `yield_again`, `resume`, `resume_none`, `resume_free` | `pause music` and `resume music` for conflicting audio | Yes; `over_for` represents what a procedure waited on | No command offer for these autonomous rules | Platform audio focus and actual pause/resume receipts are needed. |
| `mood_play`, `mood_switch` | Start or change music in response to a new household mood | `mood` is a class, and the two music deeds exist | SOMETHING names fired rule `mood_play`; `moody` reports the mood | `mood_switch` needs a distinct `set music` bridge. The automatic start currently reaches the shadow gate after firing. |
| `night`, `night_idle`, `away`, `away_idle`, `scene_home` | Reduce loudness at night or end playback when away; remember the mode observed | `lower music`, `end music`, daypart and scene | Reports for offer and release; no automatic volume or stop offer | Neither a selected mode nor a command acknowledgement confirms what reached the speakers. |
| `learn`, `unlearn`, `kept_gone` | Contextual taste follows observed keep or skip events | Evidence sources exist; contextual preference weights are absent | Host taste; no deed | Keep and skip support different hypotheses, neither establishes a visitor's permanent preference. |

## Habits

| Rules | Implied deed, class or reading | In the ontology | Bridge entry | Gap |
|---|---|---|---|---|
| `repeat`, `usual` | Retrieve the last or the usual contextual request | An `assumed` evidence source exists | `kind: replays`; `seeking` report | A ranked match needs the original request, source, daypart and actor. |
| `replay_it` | Re-evaluate the exact resolved card's deed | Yes for downstream mapped deeds | `replay` reports the target domain; its card supplies the deed | The lookup result is a provenance claim and carries no fresh consent by itself. |
| `replay_once`, `replay_none` | Avoid duplicating one-time work; abstain on a missing match | Lasting deeds exist; repeatability per intent is absent | Lookup only; no deed or receipt | The current static list is per domain. An unknown domain needs an explicit resolution, especially after delegation. |

## Temperament

| Rules | Implied deed, class or reading | In the ontology | Bridge entry | Gap |
|---|---|---|---|---|
| `steady`, `steady_again`, `steady_wished` | Context sets aside a tone temporarily | `mood` exists; speech context and temperament are distinct local dimensions | MOMENT is local; `held` reports the tone | Emergency, distress and technical focus need observed context and a scope limited to this voice. |
| `relax`, `relax_wished`, `relax_free` | Return to ordinary speech when the context passes or keep an active explicit wish | No lifecycle for a voice override | MOMENT is local; `free` reports the ordinary voice | Captioning these as scene changes would imply unrelated device effects. |
| `wish`, `wish_held`, `wish_again` | `tune mood` on an explicit wish | Yes, mild and distinct from `set scene` | MOOD offers `tune mood`; `wished` reports the temporary tone | The expressive values need their own concept scheme across voice and music. |
| `natural`, `natural_wished`, `natural_free`, `lapse`, `lapse_wished`, `lapse_free` | Return to native temperament on release or expiry | No override expiry relation | YOURSELF is local; `free` reports the return | An expiry reading belongs to the individual override. |

## Escalate

| Rules | Implied deed, class or reading | In the ontology | Bridge entry | Gap |
|---|---|---|---|---|
| `start` | `begin task` with a person's goal and available runner | Yes for the deed, class and policy | ESCALATE is person-supplied; `done` reports acceptance | The renderer needs a real runner receipt and the context the person actually authorized. |
| `busy`, `full` | Keep work within concurrency, time and availability limits | Local capacity and budget, separate from authority | `refused` report | A goal allowed by the ontology can still exceed available resources. |

## Proposed moves

- **Timer lifetimes.** Use OWL-Time to describe each occurrence's interval and schema.org Schedule for the
  recurrence. Preserve the host as owner of the actual slot, schedule and mode trigger. Project `ahead`
  or `coming` from its schedule, and `over_for` only from a matched wait's completion. B04-C01-end
  distinguishes an ordinary timer announcement from the mood. B01-C06 keeps several timers tied to their
  cooking steps. B01-C08-S03 supplies the restart case where only recorded state can be restored.
  [OWL-Time](https://www.w3.org/TR/owl-time/) · [Schema.org Schedule](https://schema.org/Schedule)
- **Music and taste.** Move the deed classification for `mood_play` and `mood_switch` to the director
  before the sound starts. Keep genre selection, time-conditioned taste and the actual recording in the
  music host. B04-C01 supports a mood influencing a selection. B01-C03 and B01-C04 show why a visitor's
  reported liking and the listener's availability should remain scoped observations. Treat listening and
  the recording as associated concepts. [Schema.org ListenAction](https://schema.org/ListenAction) ·
  [Schema.org MusicRecording](https://schema.org/MusicRecording)
- **History and repeatability.** Describe the reconstructed request with PROV-O `wasDerivedFrom` and feed
  the match as `assumed` until confirmed. Move repeatability from a coarse domain list to the resolved
  deed, actor and target. Keep retrieval and ranking in the history host. B03-C01 supplies the recording
  that is played again. B03-C03 and B05-C03 preserve the distinction between a past activity, a
  suggestion and a fresh agreement. [PROV-O](https://www.w3.org/TR/prov-o/#wasDerivedFrom)
- **Temperament.** Align explicitly shared labels through SKOS. Keep the slow synthetic baseline, the
  conversational override and the household's music cue as distinct readings with their own expiry and scope.
  B04-C02-end supplies the bounded demonstration. B04-C03 keeps the current context able to restrain an
  otherwise playful baseline. [SKOS](https://www.w3.org/TR/skos-reference/)
- **Delegation.** Use a potential action to describe a contemplated goal with its requesting actor and
  separate provenance for the resulting work. Keep runner load and budget in the host. Carry permissions
  through each downstream deed. B03-C01 requires negotiating research priorities within the available
  budget. B03-C02 supplies a concrete multi-step search request.
  [Schema.org Action](https://schema.org/Action) · [PROV-O delegation](https://www.w3.org/TR/prov-o/#actedOnBehalfOf)

The alignment is metadata. Its match goes from the Nina term to the external IRI. `broad` points to a
broader external concept, and `related` marks concepts that should retain their separate meanings.
`python3 ontology/check.py alignment` checks the current inventory, including the selected temporal
and provenance predicates. The normal ontology check runs the same coverage check.

## Shadow and enforce measurements

Each fixture ran on seed 1 using `sitl/run.sh <scene> --gate shadow` and `--gate enforce` on
metisc `e6b1150`, metispy `0570c4b` and metis-agent `3f6a0e8`. All six matched in each mode.

| Scene | Deed | Shadow | Enforce | Observed act |
|---|---|---|---|---|
| B01-C06 cooking timer | begin timer | go | go | The timer member started a slot. |
| B03-C01 recording again | begin music | go | go | Habits fired `replay_it`. The gate evaluated the matched music card as Nina, and music fired `play`. |
| B03-C01 indirect research control | begin task | turned away | turned away | The runner's `start` rule fired in shadow. Enforce withheld the request. |
| B03-C02 mechanism search | begin task | go | go | Escalate accepted the guest's goal under the fixture's free load. |
| B04-C01 music by mood | begin music | go | go | `mood_play` fired in both modes. G1 records its verdict after the fact. |
| B04-C02 temporary demonstration | tune mood | go | go | `wish` selected lively and `lapse_wished` restored the ordinary voice at expiry. |

The initial music probe found that the simulator accepted the world mood change while the `mood_new` port
stayed inactive. The simulator now sets the semantic world's live boundary using the pinned API. With the
same taste report, the music member fires `mood_play`. The service control also exposed a dispatch error.
Enforce used the deed’s mild mark before checking the asking role. Immediate dispatch now checks the
existing agency facts, and the denied request waits for the director without reaching the runner.
The history case hands a fixture-supplied lookup result
through the actual habits member and the target card. The simulator observes symbolic timer, playback and
runner acts. External timer scheduling, audible playback and work by a task runner need their own receipts.

The alignment check covers 102 terms. Ninety have external matches and 12 carry explicit local reasons.
A negative control that removed `quality.noise` failed the check. The terms reference the public vocabularies
directly. [SAREF core](https://saref.etsi.org/core/) · [SOSA and SSN](https://www.w3.org/TR/vocab-ssn/) ·
[FOAF](http://xmlns.com/foaf/spec/) · [Wikidata weather](https://www.wikidata.org/wiki/Q11663)

The 13 Round 4 book scenes still match in shadow, including the reviewed office publication and the caption
removal. All 37 recorded baseline scenarios match. The ontology consistency check and all 29 world
contract schema and compile checks passed.
