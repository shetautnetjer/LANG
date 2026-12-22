# COG-05 · When should Aya start a repair early?

**Keep the dependency rule in charge.** Preparing a likely repair while LANG checks the original workflow saved elapsed time on this CPU pilot. A small Boros network learned a useful signal, but did not reliably outperform a deterministic check of indirect prerequisites. Two eligible logical CPUs yielded a repeatable benefit over waiting. The one-CPU result was inconclusive.

[Primary plan](PLAN.md) · [Worker task](TASK.md) · [NeuralSplice study](NEURALSPLICE.md) · [Safety audit](audit.json) · [Primary results](results.json) · [Capacity follow-up](capacity-results.json) · [Second timing run](repeat/results.json)

## What was tested

A release workflow is a directed acyclic graph of checks. Each check starts incomplete and can finish after its prerequisites. A release guard names the checks that must be complete. Sometimes removing a name from the guard is safe because a remaining check implies it. Sometimes that edit allows a release before required work finishes.

The advisory decision is whether to **prepare and verify a minimal replacement gate while the original is being checked**. A safe original is retained. An unsafe one needs a verified repair, even if the policy initially waited. Extra work finishes and is charged even if discarded. No action changes a real deployment.

Five fresh Codex agents participated, isolated by separate task contexts and instructions on a shared host. Iris and Jade wrote the development proposal functions. They converged on nearly identical algorithms. Topaz wrote a memoized solution after the first forecasts were frozen. Amber and Opal were separately given the first six early cases without verdicts and returned direct answers. All 12 direct submissions met the independent oracle and passed LANG. The first six deferred originals needed no change. Direct submissions cover six cases in the held-out set, not 12 additional independent cases. The direct dispatch was orchestrated by the session. The native planner does not spawn cloud agents on its own.

The timed study measures the agents' executable proposals. It includes launching the C++ board and LANG processes, generating candidate code, waiting for discarded checks and independent validation. Model authoring, live chat latency, tokens, offline training and retrospective audits are outside these timings. This measures a bounded software operation on generated workflows. It does not establish an end-to-end speedup for an LLM conversation, real repository fixes or GPU inference.

## Results

Every table reports sums of per-workflow medians in milliseconds. The predeclared cost is elapsed time plus half the total CPU time. This deliberately prices resource consumption separately from latency. The coefficient is an experiment choice. The live comparisons include policy inference and use the same offline C++ harness command in every arm.

| 36 held-out layered workflows, live | Early jobs | Discarded | Wall ms | CPU ms | Weighted cost |
|---|---:|---:|---:|---:|---:|
| Wait for original | 0 | 0 | 498.81 | 504.07 | 750.84 |
| Follow all prerequisite links | 18 | 0 | 416.27 | 520.21 | 676.86 |
| Frozen Boros | 18 | 0 | 421.05 | 526.85 | 685.26 |

Boros reduced elapsed time by 15.59% versus waiting. The paired bootstrap interval was 6.33% to 23.35%. Weighted savings were 8.73% with an interval of −0.42% to 16.35%. Against the dependency rule, Boros was 1.15% slower on elapsed time and the interval crossed zero. The repeat found 18.67% savings versus waiting and 3.51% versus the rule, again inconclusive against the rule.

In a separate five-repetition paired measurement, both actions ran for every test case. Relative to those same observations, Boros matched the less expensive action in 34/36 cases. Always starting matched 20/36, always waiting 16/36, reacting to any missing requirement 27/36, and full prerequisite traversal 34/36. Two safe cases happened to time better with extra work. The hindsight choice includes measurement noise. In the repeat the less expensive action matched Boros in 34/36 again, this time with only 16 wins for early launches. See the test section of [results.json](results.json) and [the repeat](repeat/results.json). Replay costs exclude routing differences.

### A controlled failure

After the primary study, we designed [24 matched pairs](STRESS.md) whose ten features were identical. In one graph C implies A via B. Changing a single dependency of B removes that guarantee. Boros receives the same vector on both graphs and must make the same choice. It started work on all 48 cases, including 24 unnecessary repairs. The exact rule started 24. Boros took 776.60 ms versus 711.53 ms for the rule and used 1,082.56 versus 869.53 CPU ms. The resulting weighted penalty versus the rule was 14.94%, then 16.42% on the repeat. This is an intentional counterexample to the feature set, not an estimate of how often it occurs in production.

### When two workers compete for one CPU

The [capacity experiment](CAPACITY.md) retrained a second adviser using only the original 72 training workflows at two affinity widths. It also received the full prerequisite rule as an input. Both masks were tested on the same 36 new workflows. Restricting Linux CPU affinity limits eligible logical CPUs. The host was shared.

| Live follow-up | Boros early | Wait ms | Dependency rule ms | Boros ms | Boros savings vs wait, 95% interval | Repeat savings |
|---|---:|---:|---:|---:|---|---:|
| One eligible logical CPU | 17/36 | 448.25 | 439.89 | 444.85 | 0.76% [−2.78%, 4.18%] | 3.65% |
| Two eligible logical CPUs | 18/36 | 432.31 | 363.91 | 370.23 | 14.36% [6.16%, 20.78%] | 14.38% |

With two CPUs, Boros saved 9.25% of the weighted cost versus waiting. The explicit capacity rule achieved nearly identical cost. With one CPU, Boros still launched early in 17 of 18 necessary cases and in all 18 on the repeat. It has not learned reliable abstention under contention. Do not promote the learned controller on this evidence. The single-CPU capacity rule and waiting issue identical work. Their different measured times illustrate noise in short runs.

All intervals resample whole workflows, pairing treatments within workflow, with 5,000 draws. Matched stress pairs stay together. These intervals reflect variation among the sampled cases, not systematic clock drift, deployment diversity or uncertainty across training seeds.

## Verification and data boundaries

- [workflow.py](workflow.py) owns the state transitions, release action and invariant. Only sorted, distinct, existing guard IDs can be supplied. LANG checks reachable states for early release. A separate bit-mask enumerator compares the set of legal release states against the fixed goal, including non-vacuity and minimality. A gate demanding every possible check can pass the safety invariant while blocking valid releases. The independent check catches this.
- In [race.py](race.py) the COG-04 board selects one or two immediate jobs. The host coordinates a conditional fallback if the first job fails, binds the revision and handles results. The active branch is advisory. The driver aborts on invalid evidence, errors or timeouts. The Python workers were reviewed for this experiment and run in-process. This is not a sandbox for untrusted code.
- [protocol.aya](protocol.aya) models a ticket, a verifier decision, necessity, one invalidation and a commit. LANG explored 35 states without violating the invariant. Removing the stale-ticket, need or proof check produced three concrete counterexamples. A separate control reached a valid commit. The model abstracts the coordinator. It does not prove the Python implementation, the verifier, or arbitrary concurrent execution correct.
- [audit.py](audit.py) and [capacity_report.py](capacity_report.py) regenerate the workflows, execute both original and replacement programs, compare against the independent oracle and check every recorded disposition. Five malformed or wrong proposals were rejected. No incorrect release decision was observed within the declared finite workflows.
- Each full timing pass includes 3,996 policy trials and 6,660 LANG calls across 192 distinct workflow inputs, including training, repeated treatments, stress cases and the capacity follow-up. The second pass reuses those inputs. Both passes have their own model checkpoints, predictions and compressed trial records. Totals exclude separate audits and direct agent checks.

The original Boros model takes ten pre-execution features from the graph and current guard. It predicts (wait cost − early cost) divided by the larger cost. Positive scores authorize early work through the board. The second model adds a capacity bit and a bit for uncovered requirements after prerequisite traversal. Both use the portable Python implementation, 12 hidden units, seed 5005, 160 epochs, batch size 12 and learning rate 0.04. The model is never the verifier. Neither GPU nor native Rattle verification ran.

## Reproduce on Linux

Use Python 3.12, GCC 14 or compatible C++20, OpenSSL development files, CMake and Ninja. From a parent directory place these checkouts side by side.

- [cognitive-sdk at 3ed6aa8](https://github.com/shetautnetjer/cognitive-sdk/tree/3ed6aa84c3091683032ae4e2b13d810ae4e17c8a) in sdk
- [cognitive-harness at 72841d8](https://github.com/shetautnetjer/cognitive-harness/tree/72841d8cdc7c8e1de60976abcd569e15c46b0ae7) in harness
- [Boros at 09a130a](https://github.com/RattleSolana/boros/tree/09a130a8bb7bd44781cc690d7bc270a6489f7969) in boros
- This research branch in LANG-01

```bash
cmake -S harness -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DCOGNITIVE_SDK_SOURCE_DIR="$PWD/sdk"
cmake --build build -j4
ctest --test-dir build --output-on-failure
export EXE="$PWD/build/adi-harness"
export PYTHONPATH="$PWD/boros${PYTHONPATH:+:$PYTHONPATH}"
cd LANG-01/cog05
bash check.sh
```

The check builds the native LANG verifier from source, checks the evidence hashes and repeats model training, verification and reporting for both stored runs. For new measurements use `bash rerun.sh` on a Linux host with at least two eligible logical CPUs. This writes into a new temporary directory and leaves the stored results untouched. It reuses submitted agent code. It does not launch new LLM sessions. Inspect the saved trials with `base64 -d evidence/live.gz.b64 | gzip -dc`. Use elapsed and CPU figures separately when revisiting the price of wasted work.

## Next test

Use independent histories of multi-file changes where checking a prerequisite is expensive and its result uncertain. Compare a verified dependency filter plus a learned cost estimate against the filter alone. Measure agent tokens, queueing, cancellation and discarded work. Keep this CPU study separate from the later NeuralSplice GPU trial.
