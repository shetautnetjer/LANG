# COG-04 · When should the harness trust a specialist?

**Keep file history as the default for these builds.** Both Boros advisers triggered retraining. Neither version earned a live role on the selection window. We kept all four model checkpoints for comparison. The subsequent two evaluations support that decision. The harness always ran every check.

Read the [design](PLAN.md), [paper study and derivations](STUDY.md), [frozen decisions](models/frozen.json), [held-out audit](models/audit.json) and [prospective result](live.json). CPU only. These are private review branches.

## What ran

Four fresh Codex agents proposed independent single-file C++ edits to a [fixed cognitive-sdk checkout](https://github.com/shetautnetjer/cognitive-sdk/tree/0d115b0b9e207ad89be254d9ed6c9478929b5d4c). They worked in separate directories on a shared cloud host. Isolation came from task instructions, separate contexts and data cutoffs. Each edit was applied alone to clean source. The fixture includes both harmless edits and intentionally seeded regressions. These are real builds on one project, with no claim of production incidence or previously unseen repositories.

Each build ran four SDK executables and eleven functions isolated from the aggregate test. Some checks cover the same code. A failure means a nonzero exit in this suite. The suite cannot establish that all defects were observed. Link labels indicate a changed Debug executable hash within one build root. Debug metadata can change bytes without a semantic change.

| Cohort | Edited builds run | Distinct used | Failing among used | Role |
|---|---:|---:|---:|---|
| Alpha | 24 | 24 | 14 | 16 fit, 8 screen |
| Beta | 24 | 21 | 8 | 13 monitor and add to training, 8 select |
| Gamma | 24 | 24 | 16 | Held-out author after freezing routing |
| Delta | 12 | 12 | 8 | Supplemental prospective test after Gamma |
| Total | 84 | 81 | 46 | 1,260 check executions on edited builds |

Two clean controls per agent added 120 check executions. All passed and all four original executable hashes were restored in each directory. The three duplicate Beta edits are recorded in [frozen.json](models/frozen.json). One duplicate Delta proposal was replaced by its author before scoring or building. No Gamma edit duplicated an earlier changed file, but 13 of 24 touched earlier lines, 12 touched training lines and all six files were familiar. The unit of evidence is the build, never each test as an independent observation.

## Decision and evidence

The [harness](https://github.com/shetautnetjer/cognitive-harness/tree/72841d8cdc7c8e1de60976abcd569e15c46b0ae7) issues two native work tickets per training round. The Python adapter fits 33–12–1 portable Boros networks for 60 epochs on CPU, replays the training evidence and reloads the checkpoints. Features include file identity, check identity, a hand-coded affinity and edit syntax. They exclude test results, timings, executable hashes and future changes. File history shrinks each file-specific target rate toward the overall target rate with two virtual observations.

The [C++ SDK](https://github.com/shetautnetjer/cognitive-sdk/tree/3ed6aa84c3091683032ae4e2b13d810ae4e17c8a) scores completed windows. Trust requires an advantage of at least 0.005 in loss, six or more builds, and at least one failing build for test ranking. These experimental thresholds still need calibration. The link loss is mean squared probability error. The test loss adds 0.25 times the fraction of checks before the first failure, averaged over failing builds and normalized by 14.

| Decision window | Link loss, history / v1 / v2 | Test loss, history / v1 / v2 | Both roles |
|---|---|---|---|
| Alpha screen | 0.03520 / 0.11386 / — | 0.05604 / 0.05511 / — | Request retraining |
| Beta monitor | 0.07069 / 0.13375 / — | 0.03099 / 0.04238 / — | Request retraining |
| Beta selection | 0.01649 / 0.13473 / 0.06075 | 0.03932 / 0.05280 / 0.05730 | Retire both versions |
| Gamma audit | 0.01588 / 0.11499 / 0.05136 | 0.04617 / 0.05581 / 0.05505 | Keep history |

The 37-build retraining set contains Alpha and the first 13 unique Beta monitoring examples. The Beta selection builds never entered training. The primary decisions and shadow ranking checkpoint were committed locally before examining Gamma outcomes. See [window-level scores](models/windows.json) and [held-out scores](models/heldout.json). The trust, promote, suspend and invalid-input paths also have synthetic unit tests. No specialist gained trust on the live study.

### What found a failure first?

| Ordering method | Gamma first hits / 16 | Mean checks to first failure | Delta first hits / 8 | Mean checks to first failure |
|---|---:|---:|---:|---:|
| History | 15 | 1.125 | 7 | 1.250 |
| Boros v2 | 12 | 1.3125 | 6 | 1.375 |
| NablaPO-inspired ordering | 15 | 1.0625 | 7 | 1.125 |

Gamma comparisons replayed the same outcomes in each proposed order. For Delta we saved [scores and order](prospective.json) before compilation. History determined the actual order of every check. Alternate orders are counterfactual replays assuming no order effects. An independent audit checked the source hashes, restored binaries, ordering and scores. The ranking method saved one earlier passing check in replay on each batch. On Delta it advanced one failing test from third to second. Check costs differ and the whole suite still ran. No runtime improvement or reduction in total compute is established.

The [exploratory controls](controls.json) found no consistent gain from adding hidden features to file-specific test corrections. The [numerical extension](STUDY.md) showed why a step-by-step improvement check can still miss a finite deadline. In a 72-system follow-up a bound routed 24 to the learned correction and 48 to conjugate gradient. All finished, as did conjugate gradient alone.

## Reproduce

Use Linux, GCC 14.2, CMake, Ninja, Python 3.12, NumPy 2.3.5 and [Boros at 09a130a](https://github.com/RattleSolana/boros/tree/09a130a8bb7bd44781cc690d7bc270a6489f7969). Place the pinned input SDK in sdk03, the two COG-04 native revisions in sdk04 and harness04, Boros in boros, and this repository in LANG-01, all under one folder. Start there. The SDK under test stays at the original revision. The host uses the new SDK to evaluate it.

```sh
root="$PWD"
cmake -S harness04 -B build04 -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DCOGNITIVE_SDK_SOURCE_DIR="$root/sdk04"
cmake --build build04 -j4
export PYTHONPATH="$root/boros${PYTHONPATH:+:$PYTHONPATH}"
cd LANG-01/cog04
bash check.sh "$root/sdk03" "$root/sdk04" "$root/harness04" "$root/build04"
```

This replays the stored builds, retrains into a temporary folder, compares the checkpoints and decisions, runs CTest, verifies Delta, reruns the numerical studies and checks the prior COG-03 regression and controls. Exact floating-point output can vary by platform and numerical library. The study used portable Boros replay. No native Rattle proof, GPU or CUDA result is implied.

To actually rebuild the supplied edits in disposable trees, run from this directory with the variables from above. Each folder receives cases.json and an unmodified sdk folder. The runner creates run/source, build logs and receipts.json. The fixtures deliberately exercise failing tests. Review patches before running them in a new environment.

```sh
export PYTHONPATH="$root/harness04/tools:$PYTHONPATH"
scratch=$(mktemp -d)
for cohort in alpha beta gamma delta
do
    dir="$scratch/$cohort"
    mkdir "$dir"
    cp -R "$root/sdk03" "$dir/sdk"
    cp "data/$cohort.json" "$dir/cases.json"
    if [ "$cohort" = delta ]
    then
        python prospective.py build "$root/sdk03" "$dir"
    else
        python run_sdk.py "$dir"
    fi
done
```

Decode any saved run with `base64 -d data/gamma.gz.b64 | gzip -dc`, substituting its cohort name. Test values contain the process return code, output digest and measured milliseconds. Compare labels and within-root binary changes across reruns. Absolute paths in Debug builds and elapsed times can vary. The compressed receipts contain no agent conversations.

## Next decision

Before spending GPU time, use independent multi-file history from a different SDK or held-out component, compare against the build system's own dependency information, separate the aggregate check from its children, and measure elapsed time in randomized paired runs. Keep advice in shadow evaluation until it improves over inexpensive alternatives. The [study](STUDY.md) specifies the proposed cost-sensitive objective.
