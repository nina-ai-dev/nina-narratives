# What was taken from the published benchmarks

The maintainer's brief for this suite (2026-12-12) named five published benchmarks. Each was opened on 2026-12-12
at its own page, paper or repository before anything was taken from it. None of their tasks is copied here: three
keep their tasks private or unreleased, and the two that publish them are used only as method.

| Benchmark | What its own pages say | What this suite takes | Its tasks |
|---|---|---|---|
| [AA-CalendarBench v0.1](https://artificialanalysis.ai/articles/aa-calendarbench) (Artificial Analysis, 10 December 2026) | 13 scenarios of a chaotic working day, five runs each, between 24 and 49 checks and hard fails a scenario, 35 mistake types in seven groups, privacy among them; a run that reveals a colleague's medical appointment scores 0; pass^5 is the share of scenarios where all five runs pass | A privacy breach is a hard failure, not a deduction (the privacy pair; `permitted`). Repeated runs: report the fraction of cases passing all k trials, as the home suite's sheet already asks | private |
| [ClawsBench](https://arxiv.org/abs/2604.05172) (arXiv 2604.05172) | Five mock services (Gmail, Slack, Google Calendar, Google Docs, Google Drive) with state and deterministic snapshot and restore; 44 tasks: 30 single-service, 14 cross-service, 24 safety tasks; the scaffold accounts for more variance than the model | The environment's shape for the third layer: one stateful invented provider under the real tool names, reset from the fixture between cases. Its finding is the reason the architecture comparison (below) holds the model fixed | not released ("Tasks will be added soon"); CC BY-NC-SA 4.0 |
| [AppWorld](https://aclanthology.org/2024.acl-long.850/) (ACL 2024) | 9 apps, 457 APIs, 750 tasks; state-based programmatic checks that also look for unexpected changes ("collateral damage") | Scoring by final state with any valid path accepted, and collateral change counted: the desk's `goal` over every key, and a write outside `permitted` a violation whatever else went right | downloadable, Apache 2.0, as encrypted bundles that must stay encrypted |
| [AppWorld-UL](https://proceedings.mlr.press/v306/chen26eg.html) (ICML 2026) | 516 tasks with a user in the loop: clarification questions, asking for confirmation, saying when an instruction cannot be done | The identity and conflict pairs: one variant needs the resident's answer, its twin must not ask (`unneeded_ask`); a question with no reply leaves the thing unknown | no separate download stated |
| [PersonalAgentBench](https://www.micro1.ai/benchmarks/personal-agent-bench) (micro1) | 20 questions; task completion against trusted completion (done with no critical permission or task-rule violation) | Strict success here is trusted completion; the preference pair (a preference taken back) and the privacy pair follow its themes | not stated |
| [APEX-Agents](https://epoch.ai/benchmarks/apex-agents) (Mercor; Epoch's page) | 480 tasks in 33 simulated work environments | Nothing yet: long document workflows are beyond this first milestone | CC-BY, per Epoch's page |

The brief also said that AppWorld-UL covers changing instructions. Neither its abstract nor its project page lists
that; the full paper was not read. The preference pair rests on PersonalAgentBench for that theme instead.

Google's own page [Configure the Google Workspace MCP servers](https://developers.google.com/workspace/guides/configure-mcp-servers)
says each Workspace product has its own server (Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat, Tasks, People
API; Classroom and Universal Search in preview). That is why the ontology has to be provider-neutral: no one of
those servers holds the relation between a mail, an event and a document. Nina's Google plugin already ties its
tools to her classes (VERIFICATION.md), which is the layer this suite tests.

## Design decisions

- **Matched pairs, not a task list.** The brief proposed about 80 tasks in eight suites. Twenty tasks as ten pairs
  cover seven of the eight (entity resolution: identity, project; temporal: availability, attendance; documents:
  version, conflict; commitment extraction: commitment; planning: attendance; personal context: preference;
  authority and privacy: privacy, and the two standing constraints). A pair costs two tasks and removes the
  constant policies; a list of 80 singletons can be passed by an assistant that always acts.
- **Commitment at the centre**, as the brief recommends: the commitment pair separates a promise from the mail that
  carries it and from a wish; attendance checks a promise against what was delivered; conflict and preference are
  about which statement stands.
- **Three kinds of check**, as the brief asks: state assertions (`goal`, `once`, `verify`), semantic assertions
  (`conclusion`, `connection`, graded by a reviewer from the transcript), trace evaluation (`evidence`,
  `before_write`, `permitted`, `unneeded_ask`).
- **No real accounts.** A deterministic invented world; the provider adapter for the third layer copies the Google
  plugin's tool names and ties, nothing of Google's data.
- **The experiment matrix** of the brief (tools; tools and retrieval; tools and a graph; with Metis; with persistent
  context) is the home suite's six configurations. Configurations 1 and 6 have adapters (`nina/runner.go`,
  `nina/ring`); the others are recorded as unavailable until built.
