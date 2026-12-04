# The Life and Times of Nina

Literary experiences and a top-down symbolic cognition catalog for Nina, a persistent artificial home companion.

The literature is the source, not the output of the rules. We author plausible and surprising experiences, formalize candidate mechanisms in Metis, sample generative traces, and compare them with independent narratives and consented real observations.

## Repository map

Start with [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how the parts fit, where each lives, how it is tested.

- `narratives/`: canonical fiction. Volume I (books 01–09, the home) and Volume II (`volume-02/`, the office).
- `persona/`: character and temperament continuity.
- `ontology/`: Nina's abstract knowledge in eight reasoning domains, and the bridges to the plugins' domains.
- `cognition/`: generic behaviour rules derived from the books (`aspects/`: the extraction by aspect).
- `interfaces/`: member interfaces and world contracts (the semantic world is the only way in or out).
- `workspaces/`: compositions. `live` (the deployed catalog), `persona` (her own domains, no plugin), `home` and `office` (research).
- `devices/`: the device half of the composition. Most packages are links to the plugin repositories.
- `plugins/`: plugin domains in design (the kitchen), until they have repositories of their own.
- `sitl/`: the simulator, certification, the language-model test mode and the task list (`TASKS.md`).
- `counterfactuals/`, `evaluation/`, `methodology/`, `notes/`: alternate histories, evaluation material, method, design notes.

## Related projects

- [nina-live](https://github.com/nina-ai-dev/nina-live): operational agent, event log, semantic world and persona.
- [nina-ha-integration](https://github.com/nina-ai-dev/nina-ha-integration) (was acasa): home integration and deployment.
- [nina-plugins](https://github.com/nina-ai-dev/nina-plugins): the plugin marketplace. The plugins are [nina-ha-plugin](https://github.com/nina-ai-dev/nina-ha-plugin), [nina-google-plugin](https://github.com/nina-ai-dev/nina-google-plugin) and [nina-communication-plugin](https://github.com/nina-ai-dev/nina-communication-plugin). Check them out beside this repository.
- [metis-catalog](https://github.com/metis-lang-dev/metis-catalog): shared symbolic domain packages.
- [Claudia](https://claudia.gallery): creative inspiration; Nina is an original fictional character.

## Status

A literary corpus and the symbolic catalog derived from it, certified in CI on every push (`sitl/certify.sh`). Parts of it are deployed through nina-live (`workspaces/live`). Stories are fiction; their events and characters are not evidence about real people. No empirical probabilities are inferred from authored frequencies. Known gaps are listed in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#known-gaps-2026-12-02).


## Working here

This repository is public: no private household logs, credentials or identifiable personal information. Work on a branch and open a pull request; the maintainer merges.

## Book I formalization review

Executable research candidates and reproducible simulations are in [workspaces/home/scenarios/volume-01/book-01](workspaces/home/scenarios/volume-01/book-01/README.md). Read the [evaluation report](evaluation/book-01/REVIEW.md) for mechanical results, narration failures, preserved counterexamples and questions for the creative team. These proposals are not deployed home rules.

## Licence

Apache-2.0 (see [LICENSE](LICENSE) and [NOTICE](NOTICE)), for everything in this repository: the rules, the ontology and the stories.
