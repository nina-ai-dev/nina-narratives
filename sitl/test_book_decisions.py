"""One changed observation per exchange. Run the actual home and office members.

Task, asset and channel names are the finite slots of each workspace. The host
has already interpreted the words, including whether the floor is open.
"""
from collections import Counter
from pathlib import Path

import pytest

from ontology import weights

ROOT = Path(__file__).resolve().parents[1]

# Scene, member, common facts, added evidence, expected result,
# alternate evidence, expected retained state or other result.
PAIRS = [
    # Authority and consent
    ("B01.06.02", "commitments", "consented_plan(dinner,original)",
     "change_consent(dinner,simple)", "consented_plan(dinner,simple)",
     "change_consent(call,simple)", "consented_plan(dinner,original)"),
    ("B02.01a", "social", "group_turn(group)", "nina_addressed(group)", "reply_due(group)",
     "nina_addressed(hall)", "group_turn(group)"),
    ("B02.01c", "commitments", "group_assent(dinner,group)", "offered_slot(dinner,group)",
     "confirmed_slot(dinner,group)", "", "group_assent(dinner,group)"),
    ("B02.03", "commitments", "offered_slot(dinner,group)", "group_assent(dinner,group)",
     "confirmed_slot(dinner,group)", "group_assent(call,group)", "offered_slot(dinner,group)"),
    ("V02.06.1", "commitments", "suggested_booking(exhibit,original_slot)", "planning_requested(exhibit)",
     "booking_proposed(exhibit,original_slot)", "", "suggested_booking(exhibit,original_slot)"),
    ("V02.06.6", "social", "shared_component(family_photo,ioana)", "display_permission(family_photo,ioana)",
     "displayable_component(family_photo)", "display_permission(family_photo,doru)", "shared_component(family_photo,ioana)"),
    ("V02.06.7", "social", "group_turn(hall)", "nina_addressed(hall)", "reply_due(hall)",
     "nina_addressed(studio)", "group_turn(hall)"),
    ("V02.09.1", "social", "shared_component(cabinet_photo,ioana)", "display_permission(cabinet_photo,ioana)",
     "displayable_component(cabinet_photo)", "display_permission(family_photo,ioana)", "shared_component(cabinet_photo,ioana)"),
    ("V02.09.4b", "situations", "account_draft(exhibit,studio)", "reviewed_account(exhibit,studio)",
     "account_published(exhibit,studio)", "reviewed_account(exhibit,hall)", "account_draft(exhibit,studio)"),
    ("V02.10.3", "attention", "available prepared_prompt(exhibit) prompt_opening(studio)",
     "discussion_opt_in(studio)", "eligible_prompt(exhibit,studio)", "discussion_opt_in(hall)", "prepared_prompt(exhibit)"),
    ("V02.12.3", "social", "group_turn(studio)", "nina_addressed(studio)", "reply_due(studio)",
     "", "group_turn(studio)"),
    ("V02.12.4", "commitments", "offered_slot(exhibit,studio)", "group_assent(exhibit,studio)",
     "confirmed_slot(exhibit,studio)", "group_assent(exhibit,hall)", "offered_slot(exhibit,studio)"),
    # Confidence
    ("B05.02b", "social", "private_question(call,direct)", "authorized_channel(call,direct)",
     "scoped_answer(call,direct)", "authorized_channel(dinner,direct)", "private_question(call,direct)"),
    ("V02.05b", "social", "authorized_channel(exhibit,doru_dm)", "private_question(exhibit,doru_dm)",
     "scoped_answer(exhibit,doru_dm)", "private_question(exhibit,studio)", "private_question(exhibit,studio)"),
    ("V02.06.6b", "social", "privacy_boundary", "visitor_asks_about_resident",
     "resident_invited_to_explain privacy_boundary", "", "privacy_boundary"),
    ("V02.07.2", "social", "authorized_channel(visit,sorina_dm) authorized_channel(visit,studio)",
     "private_question(visit,sorina_dm)", "scoped_answer(visit,sorina_dm)",
     "private_question(visit,studio)", "private_question(visit,studio)"),
    # Commitments
    ("B01.01.02", "attention", "available reminder_offer(call)", "floor",
     "uttered(call)", "", "pending(call)"),
    ("B05.01", "commitments", "observed_plan(call,first_slot)", "agreed_revision(call,first_slot,revised_slot)",
     "plan_revision_kept(call,first_slot,revised_slot) active_plan(call,revised_slot)",
     "agreed_revision(dinner,first_slot,revised_slot)", "active_plan(call,first_slot)"),
    ("B05.02a", "commitments", "ledger(call,spoken)", "renewed(call)", "reminder_offer(call) ledger(call,queued)",
     "later(call)", "ledger(call,spoken)"),
    ("B05.04", "commitments", "ledger(call,queued) uttered(call)", "completion_report(call)",
     "ledger(call,closed)", "", "ledger(call,spoken)"),
    ("V02.08.3b", "commitments", "ledger(visit,spoken)", "completion_report(visit)",
     "ledger(visit,closed)", "completion_report(lunch)", "ledger(visit,spoken)"),
    # Observations and attention
    ("B01.01.01", "attention", "available topic_offer", "", "topic_pending available", "floor", "available"),
    ("B01.01.04", "attention", "available topic_pending", "", "topic_pending available", "floor", "available"),
    ("B01.02.02", "situations", "discrepancy(ventilation,sensor) open_issue(ventilation)",
     "explanation_report(ventilation,manual_override,resident)", "accepted_report(ventilation,manual_override,resident)",
     "explanation_report(appointment,cancelled,resident)", "considering(ventilation)"),
    ("B01.04.01b", "situations", "considering(appointment) clarification_opportunity(appointment)",
     "interruption_budget", "clarification_asked(appointment)", "", "clarification_opportunity(appointment)"),
    ("B01.04.02", "situations", "discrepancy(appointment,sensor) open_issue(appointment)",
     "explanation_report(appointment,cancelled,resident)", "accepted_report(appointment,cancelled,resident)",
     "", "candidate(appointment,cancelled)"),
    ("B01.04.03", "situations", "open_issue(appointment) explanation_report(appointment,cancelled,resident)",
     "discrepancy(appointment,sensor)", "observation_kept(appointment,sensor) accepted_report(appointment,cancelled,resident)",
     "", "open_issue(appointment)"),
    ("B01.05.02", "curiosity", "research_active promising_connection weak_support costly_demo",
     "note_capacity", "qualified_note implementation_doubted", "", "research_active"),
    ("B01.05.03b", "curiosity", "research_offer", "show_me", "discussion_active", "", "research_offer"),
    ("B01.07.02", "self_model", "human_moon_remark", "astronomy_information", "moon_known_indirectly",
     "", "human_moon_remark"),
    ("B03.01", "curiosity", "private_research_window research_permission research_budget shared_interest",
     "tasks_clear", "research_active", "", "research_budget"),
    ("B04.03a", "curiosity", "qualified_note listener_present", "conversational_opening",
     "research_offer topic_offer", "", "qualified_note"),
    ("B06.04", "situations", "open_issue(ventilation) discrepancy(ventilation,sensor)",
     "explanation_report(ventilation,manual_override,resident)", "accepted_report(ventilation,manual_override,resident) candidate(ventilation,device_fault)",
     "", "candidate(ventilation,manual_override) candidate(ventilation,device_fault)"),
    ("B07.03b", "curiosity", "open_inquiry(call)", "retirement_decision(call)", "retired_inquiry(call)",
     "retirement_decision(dinner)", "open_inquiry(call)"),
    ("B07.04", "curiosity", "source_requested(call) public_hit(call,public_link)", "requester_verified(call,public_link)",
     "verified_source(call,public_link)", "", "public_hit(call,public_link)"),
]


@pytest.mark.parametrize("pair", PAIRS, ids=[p[0] for p in PAIRS])
def test_book_decision(pair, monkeypatch):
    scene, member, common, yes, result, no, alternate = pair
    monkeypatch.setenv("METIS_HOME", str(ROOT / "cognition"))
    space = "home" if scene.startswith("B") else "office"
    path = ROOT / "workspaces" / space / "domains" / member / (member + ".llp")
    atoms = {a for _, _, e in weights._events(path) for side in (e.consume, e.persist, e.produce) for a in side}
    for seed in (1, 2, 3):
        for evidence, want, other in [(yes, result, alternate), (no, alternate, result)]:
            before = Counter(common.split() + evidence.split())
            # Public channels are valid inputs even though private_session
            # eliminates them at grounding. Check the underlying signature.
            known = atoms | {f"{p}({t},studio)" for p in ("private_question", "authorized_channel")
                             for t in ("visit", "exhibit")} if space == "office" else atoms
            assert not (set(before) | set(want.split())) - known
            fired, after = weights.sample(path, before, seed=seed)
            for atom in want.split():
                assert after[atom] == 1, (seed, fired, after)
            for atom in set(other.split()) - set(want.split()):
                assert not after[atom], (seed, fired, after)
            if member == "social" and "private_question" in evidence:
                assert not any(a.startswith("scoped_answer") and a not in want.split() for a in after if after[a])
