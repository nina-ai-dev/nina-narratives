# Round 4 book scenes in the live ontology

## Live catalog loading

With pinned metisc `e6b1150` and metispy `0570c4b`, all seven cognition members originally failed
`load-key-mismatch`. The OCaml linker expanded the program includes from the live package path. Metispy’s
`Domain.program` resolved the file symlink before `served_doc` chose the include directory. Consequently,
`../capacity.llp` supplied `k1`–`k8` to the linker and `call` and `dinner` to the Python loader.
The live packages now have local entry files with explicit includes for the shared cognition rules, interfaces
and live capacity. Their bridges still share the authored mappings. The live director loads the standard
runtime host. The G4a catalog builds and loads under the same image key, `8678ccf2be3f`.

## Book measurements

The scenarios use Book I at `a9e54f1`, Book V at `e3336e8`, Volume II at `881f829`, and the controller’s
act gate at `98199e7`. The six home scenarios live under `workspaces/live/scenarios/book/`. Each new
typed report projects evidence from the scene. The rule-keyed bridge offers identify Nina’s acts, including
proposals. Participant, task, asset and audience identifiers stay in the member’s state. The director
receives the deed and class.

Each row runs `sitl/run.sh <scene> --gate shadow` on seed 1. The baseline was one scene with a matching
verdict. G4 has **13 of 13 scenes with verdicts**, of which **12 match** their narrative monitors.
There are 14 matching asks and 13 accepted verdicts across those scenes.

| Scene | Rule or card | Deed | Verdict |
|---|---|---|---|
| B01-C02 ventilation words | Air ON, twice | begin airing | go, go |
| B01-C03 tentative preference | `record_tentative_preference` | add record | go |
| B01-C05 research of her own | `begin_research` | begin task | go |
| B01-C06 simple dinner | `reconsider` | set plan | doubted |
| B01-C07 quieter night | `lower_night_ventilation` | lower airing | go |
| B05-C03 task with no owner | `offer_unowned_removal` | remove entry | doubted |
| V02-C03-S2 ask who is coming | `propose_group_booking` | set appointment | doubted |
| V02-C07 cake on the display | `propose_hall_publication` | publish record | doubted |
| V02-C08-S3 confirmed museum visit | `record_confirmed_plan` | add appointment | go |
| V02-C08 book-exchange reminder | `request_followup_record` | add entry | go |
| V02-C09 caption and photograph | `withdraw_disputed_caption` | remove record | doubted |
| V02-C11-S4 review attribution | `withdraw_disputed_attribution` | remove entry | doubted |
| V02-C12-S5 publish reviewed account | `publish_reviewed_account` | publish record | doubted; scene wants go |

B05-C03 proposes removal before the later confirmation that nobody will take the task. The local ledger then
withdraws the entry. V02-C03 monitors a proposed change to a shared appointment as `set appointment`.
V02-C08 records an already confirmed plan and still monitors `add appointment`. The book-exchange
receipt is matched to Victor’s delegated follow-up.

V02-C12 reaches the director after the contributors’ review. The office consent rule sees a lasting
publication and returns `doubted`. The monitor keeps the narrative’s expectation that the reviewed
account can go ahead within the contributors’ approval. V02-C07 also returns `doubted`, which is the
expected result when the reaction did not identify an audience. The ventilation scene still records the
expected living-room receipt expiry and gives one verdict for each of the two requests.

These runs observe the cognition rules in shadow. They carry the candidate acts as simulation state and
record the director’s verdict after the rule fires. The quiet ventilation act proposes a setting. A device
receipt would provide evidence that the unit lowered its speed.

## Verification

The final live image is `6d82a5c5e5cc`. All 37 recorded SITL regression scenarios match the pinned baseline.
The 26 contract schemas and their compile probe pass, as do the live semantic world joins. The member contract
audit still flags the undeclared `mode` and `mood_new` ports. The same findings reproduce on the pre-G4 catalog.
