# COG-01 · A C++ harness that schedules its own verification

**Result.** Three fresh Codex workers helped add, independently check and reuse a missing planning capability. The new harness scheduled five real local checks of the candidate. It continued after a planned interruption, rejected broken evidence and did no further work on a completed replay. This is a CPU experiment with a trusted coordinator. No automatic installation or merge.

| Component | Role |
|---|---|
| [SDK at 8c92c5f](https://github.com/shetautnetjer/cognitive-sdk/tree/8c92c5f90323d2138f59ab08a64a6f41c0740e33) | C++20 dependency, receipt, cost and worker checks. Fixes JSON score round trips and includes the earlier [edge evidence correction](../sdk-evidence/README.md). |
| [Harness at a02066e](https://github.com/shetautnetjer/cognitive-harness/tree/a02066ed4c25869b8936f5566198435441adc4c4) | Exclusive work-board turn, decision trace and opt-in portable Boros scoring in C++. |
| [Coordinator](cycle.py) | Local executor for five fixed tasks. Records outputs in SQLite, rechecks evidence and validates dispatch and completion independently. |

## What improved

1. [The probe](factory.py) sent an example board to the pre-change harness. It returned no plan. The adapter assigned two fixed roles using the harness's hypothesis routing and the same [frozen contract](CONTRACT.md). Compare [before](before.json) and [after](after.json). A missing field is a narrow feature probe. It cannot diagnose arbitrary capability gaps.
2. The Codex coordinator launched a builder and a separate test author. The builder wrote the SDK operator. The verifier developed [black-box cases](audit.py) from the contract without the implementation. These were instruction-separated workers in a shared workspace. The coordinator integrated the changes, added the harness path, trained the ranker and fixed a precision loss exposed by score replay. A six-digit JSON rendering could turn different scores into ties. The SDK now preserves the value across serialization.
3. All four native CTest targets passed, including 83 SDK checks and 16 harness suites. The old interface lacked the expected response in [all 329 cases](baseline.json). The candidate passed [329 of 329](audit.json), including 116 malformed boards, with no external action or LLM call on those turns. Cases include shuffled copies. These counts do not measure independent real-world bugs.
4. A third worker used the native documentation and CLI for a simulated media release. [Its client](reuse.py) scheduled audio and render despite forecast and old passes. After simulated successful checks used all four budget units, [credits and verification remained open](reuse.json).
5. The harness selected the native suites first, then the independent audit and reuse replay, then score parity. [Three separate invocations](cycle.jsonl) show a pause after two jobs, completion of the remaining three and no work on replay. [Restart tests](restart.json) checked intact, missing, damaged, failed and stale records. A stale generation restarted at the roots. A missing prerequisite or damaged output blocked completion. A failed check returned conflict.

The public interface for coordination is a goal, revision, jobs, dependencies, budget, decisions and evidence. No private reasoning trace is collected. A job ID cannot supply command text. The C++ decision never launches processes. Codex handled development and integration. The Python runner executed only the five local checks. No live Orca, Herdr, 1Password, hosted-model API, GPU or deployment was involved.

## Which check should run first?

We trained an optional 10–12–1 Boros network from the [LANG-17](../lang17/README.md) dispatch and queue simulators. Its grouped split had 2,080 training and 528 internal test rows. [Portable verification](fit.json) replayed in Python. The C++ output matched all 1,400 clipped predictions on this machine. Native Rattle verification remains open.

We held archive out of this fit. Two presentations cover the same 175 edits with four claims each. Agents and probes also varied between presentations. On 67 edits, at least one answer changed or required missing data. A hit means the first selected check found one such claim. The cost column counts checks up to the first hit, or all four when nothing changed. Lower is better. All mandatory jobs still have to pass before the board can close.

| Ordering | First hits, named | First hits, masked | Checks, named | Checks, masked |
|---|---:|---:|---:|---:|
| ID | 6/67 | 6/67 | 560 | 560 |
| Agent votes | 27/67 | 60/67 | 539 | 506 |
| Baseline reads | 35/67 | 35/67 | 531 | 531 |
| Combined rule | 67/67 | 67/67 | 499 | 499 |
| Boros | 63/67 | 65/67 | 503 | 501 |

**Decision.** Keep deterministic planning as the default. For this dataset the combined rule prioritizes a recorded read, then a single-field effect, then votes. Its score is (8 × read + 4 × effect + votes) / 15. We added that comparator after seeing initial results. The comparison is exploratory. Archive was already studied in LANG-17. Freeze both policies before testing on a truly new workload. These are rankings on simulations, with no measured token, time or monetary savings. A score never proves completion. See [summary](benchmark.json) and [ordered rows](rankings.jsonl.gz.b64).

## Replay

Use Linux, Python 3.12 with assertions enabled, CMake, Ninja and a C++20 compiler. Check out the two native pins above and this experiment as sibling directories. Start in their parent.

```sh
cmake -S cognitive-harness -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DCOGNITIVE_SDK_SOURCE_DIR="$PWD/cognitive-sdk"
cmake --build build -j4
ctest --test-dir build --output-on-failure
BIN="$PWD/build/adi-harness"
cd LANG-01/cog01
python3 factory.py "$BIN"
DB="$(mktemp -d)/board.sqlite"
python3 cycle.py "$BIN" "$DB" --one-wave
python3 cycle.py "$BIN" "$DB"
python3 cycle.py "$BIN" "$DB"
python3 test_restart.py "$BIN" "$DB"
base64 -d rankings.jsonl.gz.b64 | gzip -dc | cmp - rankings.jsonl
```

For optional retraining, use a disposable checkout with [Boros](https://github.com/RattleSolana/boros/tree/09a130a8bb7bd44781cc690d7bc270a6489f7969) on PYTHONPATH. Run `python3 train.py /tmp/weights.hpp` from here. It refreshes fit.json and parity.json. Compare the generated header with cognitive-harness/src/cog01_weights.hpp before rebuilding.

## Scope and next test

This single-writer test trusts the coordinator, database and host. Output digests catch accidental damage. They cannot authenticate who ran a check. The generation covers binaries, scripts, contract, model references, Python version and archived data. Receipts commit per wave. An interruption inside a wave can repeat its idempotent tests. In production, bind environment and tools too, isolate workers, verify the full required manifest independently, and preserve an external release decision. One unit means one job here.

Next, give the harness an unseen SDK task with a planted stale dependency and a separate acceptance test. Measure wrong completions first, then time to the first useful failure, repeated work and total CPU time. Let a learned scorer recommend order only when its inputs match the training domain. Keep Swan, GREED and Spread Wings outside the critical path until their own acceptance tests are stable.
