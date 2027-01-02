# The Life and Times of Nina

This repository holds the books about Nina and the rule catalog used to ask whether she could behave as the stories describe. Volume I follows a persistent companion at home. Volume II places her in a community studio, where a visitor, a contributor and a manager have different standing. A scene supplies a situation and a standard for judging an outcome. Its frequency in the fiction supplies no empirical probability. Start with the [books](narratives/), [character notes](persona/) and [method](methodology/README.md).

## From a scene to a decision

1. A scenario supplies the people's words, readings and external events, with separate truth and expectations for the simulator. The semantic world projects readings to members through contracts. A specialist can report what happened or propose an act. The director coordinates the specialists. [World contracts](interfaces/) · [Simulator](sitl/loop.py)
2. A member's port (`port.llp`) describes its vocabulary in Nina's terms. For example, switching on ventilation can mean the deed **begin** on the class **airing**. A port can also identify an idea as Nina's own, or say what a report establishes. The ontology lives in this repository. A composition includes its rules in the director, so the SITL can ask that director about a concrete request between ticks. [Port reader](ontology/ports.py) · [Gate](sitl/gate.py)
3. Agency considers the deed, its class, who asked and any objections. A permitted mild act can proceed immediately. At home the owner's explicit request for a lasting change supplies consent, subject to objections. Nina's ideas, indirect requests and requests by others do not inherit that consent. The office requires consent for every lasting change. (These are the catalog's rules for the books' scenes. The deployed Nina has no owner, office or principals: whoever is speaking answers her question, and the rules that name an owner stay unreached until a planned recertification removes them; see [Premises and roles](methodology/PREMISES-AND-ROLES.md).) The contributors' review in V02-C12 supplies an approval reading for publication. In V02-C09 the photograph has no such approval. A rule cannot manufacture that reading. [Agency rules](ontology/behavior/agency/agency.llp) · [Book-scene verdicts](evaluation/ROUND-4-G7.md)
4. In shadow mode the request proceeds and the verdict is recorded. In enforce mode a request mapped to a deed can proceed, await consent or be refused. The verdict `held_nothing_against` releases a reviewed request. A fired member rule observed through a bridge is already past the point where it could be stopped, so that path only records a verdict. A world command and evidence of its effect are separate events. [Gate implementation](sitl/gate.py) · [World host](sitl/nina_world/)

### What the ontology reasons about

| Domain | Question it answers |
| --- | --- |
| Classes | What kind of thing is this, and which kinds exclude one another? |
| Qualities | What can be observed here, nearby or outside, and at what level? |
| Evidence | Which source carries more weight when accounts disagree? |
| Activity | Which deeds apply to this class, which changes last, and when does an occurrence begin or end? |
| Influence | What could cause this reading, disturb another activity or give grounds for an objection? |
| Remedy | Which available deed might help? The director makes one weighted choice per cause. |
| Agency | Who may ask for the deed, and should Nina act, ask or decline? |
| Meaning | How does an external concept correspond to Nina's vocabulary? |

Each domain keeps its relations and rules in LLP, its knowledge rows in `facts.llp`, and its example traces under `sim/`. The shared entry point includes all eight. The planning sandbox beside them explores possible next steps. Cooperative planning, held menus and asynchronous offers are exercised as interactive stories. Their transcripts and critiques are research evidence, with separate runtime work required for deployment. [Ontology entry point](ontology/ontology.llp) · [Term alignments](ontology/behavior/meaning/align.yaml) · [Planning](ontology/behavior/plan/) · [Interactive experiments and stories](experiments/interactive/README.md)

In the dinner-plan experiment the person can choose a next step, change an earlier decision or stop. A card carries what is agreed and what is open. A held stage waits for an answer. With an asynchronous offer the director keeps ticking, so a change in the world can withdraw the offer before the person answers. Generation and delivery evidence let the host check which question they heard. The text SITL can use a pi-driven voice and a simulated person. The deployed voice uses Gemini Live. [Plan rules](experiments/interactive/plan_together.llp) · [Dialogue contract](experiments/interactive/DIALOGUE-CONTRACT.md) · [Recorded stories](experiments/interactive/stories/README.md)

## Which composition to use

| Location | Contents |
| --- | --- |
| [devices](devices/) | The household's packages and her core's under a home director (thirteen members, no cognition): the source builds' and the tests' image, no release's. Linked packages resolve into sibling plugin repositories (air, comfort and scenes from nina-household-plugin, agenda from nina-google-plugin). |
| [workspaces/live](workspaces/live/domains/composition.yaml) | Device members and cognition together, with attention as planner. The six home book scenarios here exercise this composition. |
| [workspaces/home](workspaces/home/) and [workspaces/office](workspaces/office/) | Research compositions for home and studio cognition. The studio has seven specialists under its office director. Shared cognitive rules live in [cognition](cognition/). |
| [workspaces/persona](workspaces/persona/domains/composition.yaml) | Her core: timers, music, habits, temperament and escalation under their director, the image every release ships. Its [place contract](workspaces/persona/README.md) names the readings a provider may project. |
| [workspaces/personality](workspaces/personality/domains/composition.yaml) | Her personality: her core and the seven cognition members of Book II under one director, attention as planner, no home. The `personality` plugin (nina-personality-plugin) ships it with her; the household plugin's image (twenty members) holds it and the household's packages. |
| [workspaces/car](workspaces/car/domains/composition.yaml) | Her composition in a car: her personality's twelve members and her routines ([devices/routines](devices/routines/)) under a director that takes the authority unit (`ontology/policy/authority`): who asks and who answers a confirmation decides, by the seat's role. Her home's images do not include it. |
| [workspaces/persona-kitchen](workspaces/persona-kitchen/) | A kitchen extension for testing remedies, world changes and dialogue choices. Its standalone joint check runs the plugin with the ontology. |

One Nina, many skills: no premises and no role; the widest image among the installed plugins runs, a device plugin brings the household's rules, and her personality ships with her. The design and where it stands: [Premises and roles](methodology/PREMISES-AND-ROLES.md); the parts of a skill: [Skills and providers](methodology/SKILLS-AND-PROVIDERS.md); the whole picture: [Architecture](docs/ARCHITECTURE.md). The [nina-live README](https://github.com/nina-ai-dev/nina-live#readme) describes the Go host, its current gates and provider paths.

## Running and interpreting the checks

Use the sibling checkouts and versions listed in the [catalog workflow](.github/workflows/catalog.yml). With the plugin links resolved and the workflow prerequisites installed, the usual local commands are

```sh
sitl/pinned.sh
source "${PINNED:-$HOME/.cache/nina-sitl/pinned}/env.sh"
sitl/run.sh workspaces/live/scenarios/book/b01-c06-keep-the-simple-dinner.yaml --gate shadow
"$METIS_PY" sitl/regress.py
sitl/certify.sh
```

[Certification](sitl/certify.sh) rebuilds eight images and compares their hashes with their goldens. It runs ontology consistency and alignment checks, seeded traces, generated evidence/agency/remedy cases, kitchen simulations and a joint run. It builds the semantic-world helper, runs scenario regression and selected SITL, bridge and joint tests, and writes `sitl/runs/certificate.json` by default. It runs without a language model.

[Regression](sitl/regress.py) compares acts, commands, findings, expectations and the final world hash with [the baseline](sitl/baseline.json). A repeatable unwanted outcome can match the baseline. Investigate NEW, GONE, CHANGED and ERROR results, and review FIRST scenarios before accepting a new baseline. A structural surprise goes to [metis-loop](https://github.com/metis-lang-dev/metis-loop) with its trace and cited scene. Propose a rule pack, run its gates, obtain a human ruling and recertify. Keep independent evaluation episodes and negative findings. [Book I evaluation](evaluation/book-01/REVIEW.md)

**What is established.** The recorded G7 integration run matched all thirteen book scenes in shadow and enforce, including fourteen verdicts in each mode. That is a result for the revisions in the report. CI exercises the catalog at its own pins. Model interpretation, deployed device effects and household consent require their own evidence. Open work includes the household's rules as a package beside her rather than a whole image, taking an image without a restart, and binding provider writes to director decisions and receipts. [G7 matrix](evaluation/ROUND-4-G7.md) · [The rules a plugin's writes keep](https://github.com/nina-ai-dev/nina-live/blob/main/skills/nina/plugin-writing/GUIDE.md#4a-the-adapter-the-tools-of-its-module)

Keep private household logs, credentials and identifying details out of this public repository. Rules, ontology and stories are distributed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE).
