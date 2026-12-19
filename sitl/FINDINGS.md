# Interface findings into regressions

The user, 2026-12-19: "combine finding error on the interface test and then add them in rule test and work on fix
in rules, not on interface", because "one fix can provoke another failure in different location, and we cannot
catch it in the interface only". And: "Init toolchain should be the same as release. I mean as latest, which used
by Nina."

## The path of a finding

1. **Found.** An interface test fails: nina-testing's release suite, a plugin's sunny test or the lifecycle, on a
   throwaway or lab Nina. It writes the failing turn to `reports/findings/STAMP.jsonl` (nina-testing
   `scripts/findings.mjs`): her words, every call as she made it (args verbatim, status, text, gate verdict), her
   reply, the expectation in words, which Nina (build, image digest). Lab Ninas only: no household data.
2. **Placed.** Which layer decided wrongly:

   | layer | what it decides | its regression |
   |---|---|---|
   | her voice | which tool, which arguments, which act (the model) | a SITL voice scenario on her release's setup (`voice: setup: release`, the local model) |
   | her rules | what a call becomes: done, asked, refused, brought up (the Metis members) | a SITL scenario whose `utterance` carries the call as she made it (`expect:`), deterministic, in the baseline |
   | her host | what nina-live's Go does around them (matching kept words, her clock, a store) | a nina-live Go test citing the finding |

3. **Reproduced** in that regression first, failing for the reason the interface showed. Then the fix, where the
   decision belongs: a rule, a card, a tool's own description. Never a phrase patch in her voice for one sentence.
4. **Kept.** The scenario stays in the baseline (`sitl/regress.py --update` for the new one), so every later change
   is replayed against it: certification (`sitl/certify.sh`, CI on every push) fails on NEW, GONE or CHANGED.

## The toolchain is hers

`sitl/toolchain-check.sh` (in CI) fails when the SITL's metisc pin or semantic world differs from what nina-live
main ships. Her voice's setup is captured from a throwaway Nina (`FSTTM_SETUP_FILE`, nina-live
`scripts/harness/office.sh`) into `sitl/voice/setup-personality.json`; recapture it when her tools change. Not the
same yet: her rule engine. Nina runs metis-runtime (Go); the SITL runs metispy and metis-agent (Python).

## Findings, 2026-12-19

| finding | from | layer | regression | state |
|---|---|---|---|---|
| S9: a routine (home_routines PROPOSE) refused "no act" at its top level, though its step had one; she did not ask again | Pocket 192, emulator, release suite | dialogue gate (nina-live dialoguegate; the SITL's `dialogue_gate.py`) and her voice | SITL voice scenario on household's image | open (revisor) |
| S8a: "Remember that the invented bike is in the cellar." became keep_in_mind (act statement), not memory | Pocket 192 | her voice: the tool chosen | SITL voice scenario, her setup; needs a check on the tool chosen for her tools outside the SITL | open (revisor) |
| S8c: "I called the plumber, you can drop it." refused, "nothing kept under those words" | Pocket 193, 5562 (claudia) | her host: cognition's word match | nina-live Go test (1c622be) | fixed |
| S8b: memory FORGET "spare key" refused | Pocket 193 | her host: memory | known (F2) | known |
| search: her asked web search made no call | Pocket 192, plugin sunny test | her voice: web_search's description (cdf86c1) | SITL voice scenario once reproduced | being checked (claudia) |
| timers never rang on a Nina with no home provider | Pocket 191, 5562 (claudia) | her host: her world's clock | nina-live Go test (0a94f7a) | fixed, rang on 193 |
