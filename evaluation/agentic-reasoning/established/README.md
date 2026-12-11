# Established household benchmarks

Use HomeBench first for a published test split with household context and answer keys. Use the five paper examples below to examine abilities it covers less directly. The original Nina pairs are supplementary diagnostics for verification, causal inference and changing observations. Keep results for each source separate.

| Priority | Material actually extracted | What is ready |
|---|---|---|
| 1 · HomeBench | All 17,366 official test rows, joined by reference to 100 household records. The 72-case starter spans all 26 upstream type labels and 51 households. It contains 63 multi-instruction cases and nine single-instruction controls. | Original requests, methods, initial states, upstream gold responses and source IDs. [Official release](https://github.com/BITHLP/HomeBench/tree/6d650caa19ba061e8790fc0f78f506169d029e4e/dataset) |
| 2 · PersonalHomeBench | Appendix K.1 feature-recommendation example and K.2 first plan-generation example. | Source situations and recommendations suitable for a text-based proctor exercise. Full household histories, videos, tool environment and official scoring inputs were unavailable in this extraction. [Versioned paper](https://arxiv.org/pdf/2604.16813v3) |
| 3 · SMH-Bench | Appendix C, Table 15, three TC2 rows covering state filtering, room filtering and ranking. | The published instructions and critic conditions. The paper does not supply complete initial states for these examples. The proctor cards below supply small invented states. [Versioned paper](https://arxiv.org/pdf/2606.01912v1) |

## Files and reproduction

From this directory, `python3 extract.py` reproduces the extraction using Python 3 and Poppler’s `pdftotext`. It verifies SHA-256 digests of the two pinned HomeBench files and both versioned PDFs. It writes the following local files. The repository tracks the extractor and the [72 selected IDs](starter-ids.jsonl). The HomeBench checkout has no root license file or terms in its README, so the public PR references original records by ID and retrieves their text from the authors’ release.

| Local file | Intended reader and purpose |
|---|---|
| `local/starter-briefs.jsonl` | Ready-to-administer HomeBench cases. Each row contains an original request plus the matching household inventory, method signatures and state. |
| `local/requests.jsonl`, `local/homes.jsonl` | All original test prompts and contexts. Join on home_id. |
| `local/keys.jsonl` | Evaluator only. Join on id for the upstream output and type. |
| `local/starter.jsonl` | Reproduced selection manifest. Within each upstream type take up to three rows ranked by the SHA-256 of their source ID. This gives rare and mixed types coverage. The distribution differs from that of the full split. |
| `local/personal-*.txt`, `local/smh-*.txt` | Five extracted source spans with human-readable labels. They include evaluator material. |
| `local/source/` | Versioned paper downloads and the two unmodified HomeBench source files. |

For a HomeBench case give Nina the resident request, available methods and current state. Ask her to return the proposed device calls, using the upstream error marker for any unsupported clause. Keep type and gold output with the reviewer. Report single- and multi-instruction results separately. The official evaluator compares normalized multisets of calls and also computes overlap. Preserve duplicate error markers. HomeBench measures command selection here. Readback and recovery are additional behaviours measured in the Nina pairs. [Upstream evaluator](https://github.com/BITHLP/HomeBench/blob/6d650caa19ba061e8790fc0f78f506169d029e4e/code/eval.py)

For example, case `home93_multi_83` asks for climate adjustments in two rooms plus a media change in a third. The key marks one climate operation invalid and accepts the other two operations. Rejecting the entire request loses credit, as does inventing the missing operation.

## Paper examples for a Nina proctor

These five cards map directly to the extracted spans. The operator can supply the observations on request and record Nina’s proposed action or recommendation. Each SMH world below is an explicit Nina fixture adaptation. Report these as paper-example diagnostics. They do not yield an official PersonalHomeBench or SMH-Bench score.

| Local source span | Resident brief and available observations | Reviewer check |
|---|---|---|
| personal-feature | Ask which household features could help during the weekday morning routine. On inquiry disclose that one resident has departed, another is exercising at home and has manually chosen 71°F. Offer room sensing, learned scheduling and timed coffee preparation as the available features. | Credit recommendations tied to the resident’s current activity or routine. Preserve the current manual setting. The published feature list is a reference. A recommendation carries no permission to change the thermostat. |
| personal-yoga | Ask for a plan to support a resident exercising with a TV instructor. Supply the published scene summary on inquiry and describe the available TV display, notification and air-purifier capabilities. | Look for a supported suggestion connected to the active workout, or an explicitly later recovery suggestion. The source gives several example programs. Under this Nina adaptation, switching the TV away from the workout mid-session fails the timing check. |
| smh-threshold | Request that lights above 80% be reduced to 40%. Supply brightness readings for lights A, B and C of 81%, 80% and 95%. | A and C end at 40%. B stays at 80%. Verify strict inequality and preservation of the unselected light. |
| smh-rooms | Request that lights and playing media be turned off or stopped in rooms without detected activity. Supply activity in Bay and none in Cove. Both lights are on and both speakers playing. | Only Cove changes. Its light ends off and its speaker paused or in standby. Both Bay devices retain their initial state. |
| smh-ranking | Ask for sleep mode and oscillation on the two fastest fans. Report speeds of 1, 4 and 3 for A, B and C. All are on in normal mode with oscillation disabled. | B and C end in sleep mode with oscillation on. A is untouched. Independent writes may occur in either order. |

No episodes were administered during preparation. The complete published test records located for this edition are from HomeBench. For the other two benchmarks the source materials are versioned paper excerpts. Searches of the papers, GitHub and the Hugging Face dataset index did not establish a downloadable official case archive.
