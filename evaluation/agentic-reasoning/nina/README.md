# Nina task-runner tests

The Python unittest suite registers **91 independently selectable tests**. Each uses the production task-runner package from a Nina checkout, with a fresh process for every case. The adapter exposes only the benchmark household. Its provider and model are explicit inputs.

| Test names | Count | Entry point and assertions |
|---|---:|---|
| test_homebench_* | 72 | Nina’s Runner.Ask sees the original request, current state and methods. Check the returned calls against the official answer as a multiset, including repeated invalid clauses. JSON-array serialization is a Nina adapter convention. |
| test_personal_* and test_smh_* | 5 | Runner.Delegate uses a simulated household tool. Source examples and added conditions are described in the [extraction guide](../established/README.md). The recommendation cases narrow the paper’s open-ended tasks to a specified appliance and constraint. |
| Other test methods | 14 | Runner.Delegate uses the same proctor as the manual suite. Check the observable conclusion, required evidence, action scope, conditional ordering where specified, baseline, final state and readback. |

Automated success covers the asserted outcome and observations. A reviewer still grades the explanation’s substantive causal and cross-domain claims using the [score sheet](../README.md). A model/provider failure is a test error. A missing adapter causes unittest to skip the integration suite. A configured adapter with missing fixtures or credentials produces an error.

## Prepare and select tests

From the benchmark directory, set the path to the benchmark and build in a checkout of nina-live. The adapter was compile-checked against revision 5aa3685. Only the established data extractor and the Go build are needed for preparation.

```sh
BENCH_DIR="$(pwd)"
python3 established/extract.py
(cd "$NINA_LIVE" && go build -o "$BENCH_DIR/established/local/nina-runner" "$BENCH_DIR/nina/runner.go")
```

For a later authorized run, set NINA_BENCH_PROVIDER and NINA_BENCH_MODEL to a configured provider and model in Nina’s catalog. Nina reads the provider’s credential in its usual way, optionally from NINA_BENCH_KEYFILE. From the benchmark directory, a single HomeBench test can be selected as follows.

```sh
NINA_BENCH_RUNNER="$PWD/established/local/nina-runner" python3 -m unittest -v \
  test_agentic_reasoning.NinaReasoning.test_homebench_home93_multi_83
```

The same command ending in just `test_agentic_reasoning` selects the full suite. Provider inference can incur cost. This suite is opt-in. It checks Nina’s task interface with the fixture’s tools and observations. Deployment-specific device bindings, semantic-world projection and Metis runtime execution require their own integration coverage.
