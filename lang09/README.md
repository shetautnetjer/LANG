# LANG-09 · Unchanged callers and conclusions

LANG can trace an invalidation through unchanged dependents. Its reachability result asks for another check. TypeScript, a runtime assertion and Z3 decide whether the claim still holds. Results are for one small TypeScript fixture and one integer theorem with controlled edits.

## Results

| Controlled edits | Reopened | Correct reuse | Reopened and still valid | Failed or unsupported |
|---|---:|---:|---:|---:|
| Code | 9 | 1 | 3 | 6 |
| Math | 9 | 1 | 3 | 6 |

All 20 decisions matched full rechecking with the specified graphs. This is 18 rechecks, not a demonstrated wall-time improvement. A policy that reused the unchanged target unconditionally would have accepted 12 invalid or unsupported results. No production default changed.

## Code

Swan 05fedba3ec820e9b08a54dff097d34b87bca4ec3 supplied its tiny-ts fixture and bundled compiler map. Each controlled edit starts from a separate copy. The map's root and scan timestamp are reset for that baseline. The previously verified dependency chain comes from Swan's direct callers. Spread Wings 491f3cfbfa8b8dd88ba553ca916416d77a1c04f1 indexes that fixture and updates after the edit. The adapter projects both tools onto the three selected call links. It hashes the two candidate provider files and checks that report.ts and store.test.ts remain byte-identical.

    Store.total → report → summary → testSummary

Swan marked the provider stale after deletion and left report unmarked. File freshness alone cannot validate dependent behavior. TypeScript 5.8.3 checks the test and its imports with strict mode. On success Node invokes the fixture's testSummary directly. No project scripts run.

- C1, C2, C6 and C8 fail type checking after parameter, rename, deletion and field-type edits.
- C3 and C10 compile but break the expected total. C4, C5 and C9 survive rechecking.
- C7 alters the unrelated format.total. Its result can be reused.

### Shared missing link

Removing store → report from both projected maps hid four failures (C1, C3, C8 and C10). C2 and C6 still triggered a changed-edge signal. After deletion Spread Wings can suggest a different same-name candidate. A candidate is not compiler confirmation.

file_guard.py tests a second signal using TypeScript --listFilesOnly before and after. It reopens when a changed path is in either file set or a set is unavailable. In the missing-link replay, this covered all six failures while ignoring C7. This is a separate fallback experiment scored against caller.json. The scope is local files in one source directory. It assumes known changed paths and does not cover arbitrary dynamic loads, upstream build settings or transitive packages.

## Knowledge

For integer x with 2 ≤ x ≤ 9, y = x + 1 and z = 2y, the unchanged target is z ≥ 6. The graph and input schema are explicit. Z3 checks consistency before looking for a counterexample. Missing definitions are unsupported. Contradictions do not count as proofs.

- M1, M2, M6 and M7 have counterexamples. For M2, deleting the lower bound permits x = 1, giving z = 4.
- M5 is inconsistent and M9 loses the definition of y.
- M3, M4 and M10 remain provable. M8 changes an unrelated memo.

## Mechanism and independent review

invalidate.py emits a finite LANG .aya model with changed nodes and endpoints of changed bindings marked dirty. Edges from both snapshots propagate dirtiness. A reachable dirty target violates the reuse invariant and its trace explains the recheck. This Python adapter uses the existing native C++ verifier. It is a small-graph experiment. Exploring all reachable dirty sets can grow exponentially. No claim about arbitrary code, automatically discovering math dependencies or Lean proof replay.

Three fresh agents independently classified the ten math edits, inspected the code cases with Spread Wings, and checked a deletion through Swan. The first two matched all reference outcomes. The Swan reviewer confirmed the unchanged caller remained unmarked. They had distinct tasks rather than repeated trials of one task.

## Replay

Use Python with z3-solver 5.5.0.0, Node, TypeScript 5.8.3, g++ with C++20 and OpenSSL. Supply absolute paths to the pinned fixture checkout and built CLIs. Run from this directory.

    bash check.sh SWAN_CHECKOUT SWAN_BINARY SPREAD_WINGS_BINARY TSC_BINARY

The replay checks the exact reference results, including solver witnesses. Solver versions may choose different witnesses. The build path in the checker is relative to this directory. Fixture and mutation inputs are pinned for reproducibility. This is a focused CLI and fixture test, not Swan's complete microVM suite.
