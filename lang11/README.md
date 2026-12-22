# LANG-11 · When should an agent add a dependency test?

**Recommendation** Use conservative checks for this bounded expression language. Boros can rank investigation candidates. It missed two affected functions and has no authority to suppress mandatory tests.

## Experiment

Two fresh Codex agents independently supplied 12 garden and 12 travel scenarios using FORMAT.md. A third checked all outcomes with a separate Python oracle through ADE-02. Their role assignments and board events are stored in ../ade02/run.json. The fixtures were available to the experiment author while implementing the policy, so this is exploratory. They were excluded from the training CSV. Both suites alternate positives and negatives. Row order is not a model input.

Each default path reads nothing. An alternate mode can read resources, use aliases, assemble a name or return a constant. runner.cjs interprets this small language using in-memory resources. For each selected function the generator takes its supplied alternate input and records the original output as a snapshot assertion. It tests an edit and a deletion. It does not invent arbitrary inputs or infer the original program's intended behavior.

Of 48 mutation attempts, 12 functions have two related failure outcomes each. The other 12 functions are controls. A wasted probe here means a selected negative, not a test with no possible longer-term value.

| Method | Tests generated | Negative probes | Failures caught / 24 | Warm wall ms |
|---|---:|---:|---:|---:|
| Default paths | 0 | 0 | 0 | — |
| Literal substring | 9 | 5 | 8 | 0.1903 |
| Boros | 13 | 3 | 20 | 0.6426 |
| Conservative rule | 16 | 4 | 24 | 0.3244 |
| Rule plus Boros | 16 | 4 | 24 | 0.6836 |
| All alternate paths | 24 | 12 | 24 | 0.3617 |

Both missed functions used split names. The rule follows exact literal keys, considers registry values and probes computed read keys conservatively. The independent reviewer flagged whitespace sensitivity, so the rule now normalizes spaces with two regression checks. This is not a general JavaScript dependency analyzer.

Boros learned from 400 synthetic cases with grouped vocabulary, 320 fitting and 80 validation rows. Eight lexical features, portable CPU regression, threshold 0.5. The model chooses investigations. Deterministic code generates and executes the tests. Ranking scores are not calibrated probabilities.

## Costs and reproduction

results.json reports warm wall time per 24-function batch with Node kept alive (101 trials after 10 warmups). median_ms lists selection wall, total wall, and parent plus child CPU for a new Node process per batch (11 trials after warmup). Includes inference, snapshot generation and mutation evaluation. Excludes training, model loading, fixture authoring, disk persistence, default-path coverage collection outside selected probes and agent costs. The cold CPU medians were 95.37 ms for the rule, 97.88 for Boros and 101.71 for all tests. Startup dominates. Small timing differences on one shared CPU session are inconclusive. Lower probe counts do not guarantee savings.

From this directory run node test_generated.cjs to replay both stored suites. To retrain, put RattleSolana/boros 09a130a8bb7bd44781cc690d7bc270a6489f7969 on PYTHONPATH and run python train.py then python evaluate.py. These overwrite the recorded model, tests and timing data. Tested on Python 3.12 and Node 24. The larger next test needs unseen branch structures, independent input discovery, real repositories and safety-weighted misses.
