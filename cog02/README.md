# COG-02 · Can a harness verify and reuse its own SDK repair?

**Yes, for a declared contract and a trusted source of evidence.** The harness detected disagreement on an unfamiliar workflow, proposed two repair tickets and compared each submission with an independent reference. The retained implementation then scheduled its own SDK rebuild using one compilation instead of eight. The clean and incremental builds produced byte-identical test binaries and identical test outputs.

| Pinned artifact | Role |
|---|---|
| [Original SDK](https://github.com/shetautnetjer/cognitive-sdk/tree/8c92c5f90323d2138f59ab08a64a6f41c0740e33) | Baseline planner and trusted acceptance board |
| [New SDK](https://github.com/shetautnetjer/cognitive-sdk/tree/03d11a590ea964620e5ece3b85cf498fe1a59a80) | Retained implementation plus dedicated regression tests |
| [Trial harness](https://github.com/shetautnetjer/cognitive-harness/tree/e93336259b1034b0501ad205cb5fc46572f67c9c) | Discovery, bounded ticket proposals, independent response comparison |

## Who did what

The coordinator defined a [cross-revision contract](contract.md) in advance. A fresh examiner invented a tactile night sky exhibit workflow and a separate [455-case test generator](oracle.py). The examiner saw neither implementation. The harness compared plans against the [eight exhibit cases](challenge.json) and identified differences in retained evidence, selected work and status. A mismatch triggered the two predefined tickets. The benchmark supplied the requirements and expected answers. No open-ended discovery of an unspecified goal was tested.

Codex mapped the tickets to two fresh workers. Each received a separate SDK copy, its public contract and discrepancy field names. Neither received the challenge, reference outputs or competitor code. The workers shared a filesystem and were instructed to work in separate directories. The submitted changes were restricted to one C++ source file. This was procedural isolation.

The [driver](judge.py) sent boards to each candidate over stdin. An examiner built against the original SDK compared those outputs against the independent Python reference. A separate Python comparison checked agreement. The original planner required observed passes from all six gates. The driver selected the passing patch with fewer added lines under the [predeclared rule](PLAN.md). Codex integrated the selected file on private review branches. The C++ binary did not spawn agents, rewrite itself or deploy changes.

## Results

| Measure | Original | [East](submissions/east.cpp) | [West](submissions/west.cpp) |
|---|---:|---:|---:|
| Exact exhibit plans | 0/8 | 8/8 | 8/8 |
| Exact hidden plans | 94/455 | 455/455 | 455/455 |
| Redundant job selections in hidden cases | 259 | 0 | 0 |
| False completions in hidden cases | 0 | 0 | 0 |
| Added source lines | — | 97 | 129 |

The baseline had no cross-revision interface. Its exhibit results differed in the new field on eight cases, in dispatch on six and in status on three. The hidden cases include 151 invalid boards, 139 dispatches, 106 conflicts, 31 deferrals and 28 completions, including a 256-job chain. Counts measure fixture agreement. Related cases are correlated. There was no observed baseline false-completion reduction in that suite.

East filters old receipts in a separate dependency pass. West carries a second set of flags through graph evaluation. Both passed the four original CTest targets, 329 legacy cases, earlier reuse replay and 1,400-score parity check. The source-size tie-break served as a review-cost proxy. Neither solution demonstrated a general speed advantage over the other. The original examiner rejected a deliberately substituted completion for a conflict. Replaying discovery with East produced no further tickets. The [final build](postflight.json) passed five native targets, including a new seven-case history test. Boros parameters stayed fixed. They have no demonstrated role in this selection.

### Reusing the improvement

- **Actual C++ rebuild.** [self_build.py](self_build.py) first tested the original SDK against both test programs. Only the history test failed. The new planner then used compiler dependency scans, stamped inputs and checked object-file digests to recompile work_plan.cpp, relink both binaries and rerun both tests. An independent clean build used the same tests. [Observed results](self_build.json) were 5 versus 12 jobs, 1 versus 8 compilations, 2.10 versus 6.46 seconds elapsed and 2.25 versus 16.21 CPU seconds. Both totals include planning and local header scans. This is one fixed-order run on a single Linux host, without a comparison to Ninja's own incremental behavior.
- **New application.** A fourth fresh worker used the winning binary and interface docs for a [print invoice](transfer.py) with eleven integer operations. Changing freight from 165 to 225 cents per carton retained seven computations. Four reran in four waves versus eleven in six waves. Both produced 4,707 cents, matching the independent per-copy formula. At 375 cents per carton the total exceeded the 5,000-cent limit and the harness reported conflict. [All values and rerun evidence matched](transfer.json). The coordinator added cumulative budget charging and input validation to the worker's client and reproduced identical results. The five [transfer cases](transfer_cases.json) needed no repair tickets.
- **Limit found after selection.** An intentionally stale shipping stamp made the raw planner report complete while the real invoice was over budget. The [external check](evidence.py) rejected the stale manifest when compared with freshly derived inputs. Correct stamps reopened shipping and its descendants. [Regression tests](test_evidence.py) exercise edits, missing edges and duplicate jobs in both snapshots. This guard operates in the example coordinator. The SDK still trusts the caller. A shared missing dependency in both manifests or inaccurate evidence can escape detection.

## Replay on CPU

Use Linux, Python 3.12 with assertions enabled, Git, GNU C++20, CMake and Ninja. Place the three pinned checkouts in sibling directories named sdk-base, sdk and harness alongside this LANG-01 checkout. Run from their parent in a disposable workspace. Python scripts use only the standard library. The recorded run built the two submissions separately. Timings and binary digests can vary by environment.

```sh
ROOT="$PWD"
OUT="$(mktemp -d)"
cd LANG-01/cog02
python3 build.py "$ROOT/sdk-base" "$ROOT/harness" "$OUT"
PILOT="$OUT/pilot/build/adi-harness"
python3 judge.py "$PILOT" "$ROOT/sdk-base" "$OUT" > "$OUT/contest.json"
cmake -S "$ROOT/harness" -B "$OUT/final" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DCOGNITIVE_SDK_SOURCE_DIR="$ROOT/sdk"
cmake --build "$OUT/final" -j4
FINAL="$OUT/final/adi-harness"
python3 test_evidence.py
python3 transfer.py "$FINAL" > "$OUT/invoice.json"
python3 postflight.py "$PILOT" "$FINAL" "$ROOT/sdk" "$ROOT/harness" > "$OUT/checks.json"
python3 self_build.py "$FINAL" "$ROOT/sdk-base" "$ROOT/sdk" > "$OUT/build-comparison.json"
```

[Discovery](discovery.json), [baseline](baseline_blind.json), [frozen inputs](frozen.json) and [selection evidence](results.json) preserve the original run. The judge regenerates the hidden cases and checks their digest. Postflight checks the final planner source against the recorded winner. The SDK rebuild assumes a stable compiler, system headers and environment. Never accept untrusted job text as a command. No production services or external inference are required.

**Next experiment.** Hide a dependency from both declared manifests and use independent observations of actual reads to test when the harness should invalidate reuse. Track erroneous completions, redundant verification and cost separately.
