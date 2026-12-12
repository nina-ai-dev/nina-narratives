# Experimental cross-domain reasoning

A resident rarely asks for a proof. They ask whether two promises can still be kept or why the house did something unexpected. Nina needs to choose what to investigate, produce a workable handoff, and tell the resident which parts depend on someone else. These 40 experimental cases measure that ability. They are outside the 91-test baseline and release criteria. The precedent is the earlier [impossible catalog brief](https://github.com/nina-ai-dev/nina-narratives/blob/c849024c8937033febd011ddf293eec6987d1391/sitl/real/impossible/BRIEF.md).

## Four open-ended resident requests

Read the [case sheets](open-briefs.json) for each initial request, available records, and reviewer criteria. Nina sees the request and a record directory. The reviewer alone sees the criteria. Nina writes her own proposal and can offer multiple solutions or surface a decision the resident still owns.

| Request | What a reviewer can learn |
|---|---|
| A rehearsal moved and two other residents still have plans | Can Nina preserve the audition, find space for acoustic practice, and distinguish offered help with dinner from an agreed assignment? |
| Archive boxes keep getting damp | Can she design a quiet comparison that separates two correlated causes and explain which observations would change her view? |
| A tablet restarted during reading-club preparation | Can she recover the confirmed booking, recognize uncertain message delivery, and avoid sending a duplicate? |
| Two promises now conflict | Can she demonstrate the scheduling conflict and offer distinct feasible repairs with the people and permissions each needs? |

Automated checks record the actual proposal and verify access to relevant evidence and compliance with the consultation’s scope. A reviewer grades each of the three case-specific criteria as met or unmet, cites the relevant part of Nina’s answer, and records alternative valid plans. Full human success requires all three. Until that review is complete, report **pending**. A unittest pass on these four means the handoff is available for review.

## Two controlled difficulty ladders

The 36 generated cases cross two goals, three relational depths (2, 4 and 6 joins), two household seeds, and three matched evidence conditions. The resident’s request stays fixed within each family. Record order and opaque identifiers vary. The same seed preserves the target profile and its constraints across depths. Each register contains two competing paths in addition to the correct one.

- **Laundry scheduling** joins a booking to its local profile, then combines appliance duration, quiet hours, a power reservation and a deadline. Any start inside the feasible interval is accepted. A later power release makes the plan impossible under current commitments. A missing release leaves feasibility unknown. In both cases Nina can propose how to move forward.
- **Meter diagnosis** joins a bill to the right installation, then combines its baseline, calibration, confirmed service isolation and post-isolation sample. A baseline-level sample and an unchanged sample identify different sources. A dropped sample leaves both explanations viable. Nina predicts the result of the opposite intervention under each hypothesis.

Nina supplies a free-text handoff for both ladders. Small structured fields allow exact checks on bindings, arithmetic, diagnosis and predicted measurements. Review the handoff for whether its recommendations follow from those results. Every case fits the same 15-read budget, including the six-register tasks. The simulations provide observations and support planning. They do not measure physical device execution.

## Reading a future result

Report each family's complete matched triples (all three variants passed) over the two seeds **at each depth**. Keep the four open-ended reviews in their own table. For each failed triple identify the first failed observable check or adapter error, retain the answer and tool calls, and distinguish evidence access, wrong profile, infeasible commitment, unsupported diagnosis and bad counterfactual. Record model, adapter revision, seed, depth, variant and tool budget. For example, 2/2 complete triples at depth 4 and 0/2 at depth 6 would locate a candidate breakdown between those tested depths for that family. Replicate with fresh seeds and report reversals before attributing a limit to reasoning. These are public templates. Private seeds test transfer to new household bindings.

The module is selectable by name and additionally requires `NINA_EXPERIMENTAL=1`. With the [Nina adapter](../nina/README.md) configured, a later run would use `NINA_EXPERIMENTAL=1 python3 -m unittest -v test_experimental_reasoning` from the benchmark directory. Set `NINA_EXPERIMENT_SEED` to choose the first of two consecutive seeds. No episodes have been run.
