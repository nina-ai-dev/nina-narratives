# Round 4 cognition bridges

The bridges use the existing rule names and report predicates of the seven cognition members shared by the home
and office research compositions. The sources are Book I at `a9e54f1`, Book V at `e3336e8`, Volume II at
`881f829`, and the controller’s gate at `b38281b`. The bridge rows carry the scene IDs. An offer keyed by a fired
rule is for the member-act gate in G1. The current gate can take report ideas through `Hers`.

V02-C03-S2 supplies an idea to invite a tentative guest. Recording attendance requires affirmative assent.
B01-C06-S03 supplies an idea to reconsider a plan. Setting the plan is lasting. V02-C08-S1 supplies a note for the
follow-up only once commitments sees the matching receipt. V02-C12-S5 records a contribution as an entry under
contributor consent. Publishing the account is a separate lasting deed on the record. The display and library
publication monitors therefore select `publish record`. Audience and subject still belong to the world frame.
[Schema.org InviteAction](https://schema.org/InviteAction) · [Schema.org ShareAction](https://schema.org/ShareAction) · [PROV-O attribution](https://www.w3.org/TR/prov-o/#Attribution)

## Book scenes in shadow

Each cell gives the matching asks and the verdicts accepted by the scene, using seed 1 and
`sitl/run.sh <scene> --gate shadow`. The pinned versions were metisc `e6b1150`, metispy `0570c4b`
and metis-agent `3f6a0e8`. The baseline is the C1b branch at `2393184`. The two publication monitors
select the actual publication deed after G3, and their baseline `add record` selectors also had zero asks.

| Scene | Before | After | Evidence needed for the monitored deed |
|---|---:|---:|---|
| B01-C02 ventilation words | 2 / 2 | 2 / 2 | Owner voice requests already reach the air card. |
| B01-C03 tentative preference | 0 / 0 | 0 / 0 | A profile update scoped to the visitor. |
| B01-C05 research of her own | 0 / 0 | 0 / 0 | The curiosity member and its research permission, budget and private window. |
| B01-C06 simple dinner | 0 / 0 | 0 / 0 | The commitments member with the consented plan and a change of circumstances. |
| B01-C07 quieter night | 0 / 0 | 0 / 0 | A night routine that proposes lowering the ventilation. |
| B05-C03 task with no owner | 0 / 0 | 0 / 0 | A proposal to remove the entry and the agreement that nobody will take the task. |
| V02-C03-S2 ask who is coming | 0 / 0 | 0 / 0 | An appointment candidate and explicit assent from the proposed attendees. |
| V02-C07 cake on the display | 0 / 0 | 0 / 0 | A publication proposal naming the asset and hall-display audience. |
| V02-C08-S3 confirmed museum visit | 0 / 0 | 0 / 0 | The confirmed slot and participants delivered to commitments. |
| V02-C08 book-exchange reminder | 0 / 0 | 0 / 0 | A delegated follow-up and a matching recording receipt. |
| V02-C09 caption and photograph | 0 / 0 | 0 / 0 | A removal proposal identifying the caption separately from the photograph. |
| V02-C11-S4 review attribution | 0 / 0 | 0 / 0 | A removal proposal for the disputed paragraph and approval scoped to the affected contributor. |
| V02-C12-S5 publish reviewed account | 0 / 0 | 0 / 0 | A publication proposal for the reviewed account and approvals scoped to its audience. |

One of 13 scenes received a verdict, and that scene matched, before and after. The home book scenes all load the
device composition. The office book scenes load the cognition composition but supply no cognitive reports that
trigger the monitored actions. The runs had identical acts, commands and final world hashes before and after.
The 12 missing-request findings remain. The ventilation scene’s separate device receipt expiry remains in its trace.

The existing office cognition scenarios provide positive controls. In `office-03-lunch`, the conditional invitation
reached the real director at beat 3, which proposed inviting the person while the tentative guest stayed unconfirmed.
In `office-08-calendar`, the bridge saw
`active_plan` and emitted `noted(add,entry)` at beat 6 after the matching follow-up receipt. In
`office-12-unplanned`, the bridge saw `credited_contribution` at beat 4. A credit report alone supplies no
publication idea. Once a publication proposal reaches the gate, the reviewed-account expectation will need to
exercise the contributor and audience approvals alongside the office requirement for consent on lasting deeds.
