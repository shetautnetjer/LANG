# LANG-05 · How much does a wrong choice cost?

Keep the LANG-04 router as the default. Use the new regressor in shadow mode until we have more large graphs. The verifier owns the verdict. A wrong strategy costs time, and a bad safety verdict is a separate failure.

## CPU experiment

Boros (RattleSolana/boros 09a130a8bb7bd44781cc690d7bc270a6489f7969, portable CPU) learned signed milliseconds saved by resume over fresh. Positive predictions choose resume. Six pre-execution features, network 6–12–1, 80 epochs. The grouped split of 135 development edits used 108 for fitting and 27 for internal testing. RMSE was 20.56 ms versus 43.65 ms for the training mean. Small internal holdout. No launch examples trained either new model.

| Launch edits | Fresh | Resume | LANG-04 | Same-data classifier | Cost regression | Best per edit |
|---|---:|---:|---:|---:|---:|---:|
| New 18 | 1746.766 | 1275.852 | 1107.404 | 1111.273 | 1146.027 | 956.575 |
| Prior 24 | 666.545 | 469.652 | 404.082 | 412.585 | 412.662 | 338.228 |
| Prior 20-worker 6 | 17284.154 | 8395.256 | 8395.256 | 8395.256 | 6508.100 | 5949.620 |

Summed median process times in ms from replaying decisions over recorded pairs. Three trials per arm, excluding inference, compression and initial save. Prior timings come from LANG-04. These are related synthetic protocols, not production projects. The large base had 1,048,577 states. Edited reachable counts ranged from 524,288 to 1,081,344. One expensive choice accounts for the entire scale improvement. The new classifier and regressor both picked the slower arm 5/18 times, with higher total regret for regression. All 45 new edits (27 development and 18 external) agreed on expected verdict and trace between strategies. No general soundness claim.

## Crystal handoff

Zstd level 9 shrank 176,162,127 bytes to 29,749,361 (83.1% saved). Encoding took 3.10 s. Median decode plus SHA-256 check took 562 ms before 1,621 ms median resume for the reorder. Level 1 took 696 ms to encode to 61,029,720 bytes. Keep a verified plain copy for frequent reuse. Benchmark used separate processes on shared storage with uncontrolled OS caching. The trusted pin must come from outside the archive. A digest cannot establish the truth of a claim. Truncation and wrong pins failed before publication. The demonstration preserves the LANG-04 pin and limits decoded output to 512 MiB.

A fresh agent restored the 9-worker demo without reading results. It accepted A (0 vs 5,130 evaluated) and rejected B (512 vs 5,120) with the same trace as full checking. Workers 0–7 finish, then publish without worker 8. Counts measure transition evaluations, not tokens.

## Tool repairs and fresh-agent observations

Two independent agents used the real debug CLIs and tiny-ts source. Both identified main.ts:8, report.ts:5 and kinds.ts:23, and distinguished the free function at main.ts:10. Both deferred a blind rename. One flagged a stale map and the other a false recursive link. A third agent rechecked both patched tools and identified the override at kinds.ts:22 as another rename consideration. These are small qualitative probes.

- Swan a6f355a6c79f559286a1a2d3e84f694d8a15e680 now marks a known file stale when root or scan time is unavailable. Before and after probes use a copied bundled map with malformed scip_time. A stale result still requires a rebuild. Focused CLI check only. The full suite needs a microVM.
- Spread Wings 78510a06f47ffd3e54dbf19885a472b7660e85fd removes the enclosing override from JS/TS super candidates. The example now points at store.ts via import evidence. This is still heuristic. Rules bumped to 2. Debug suite passed 178/178 using a Python sqlite3 wrapper for SQL queries because the sqlite3 CLI was absent. Initial missing CLI failures and a multi-statement wrapper failure were resolved before the final run.
- Patches here are for review. Apply each in its own pinned checkout with git apply, rebuild, then run python probe.py SWAN_ROOT WINGS_ROOT. Add --before on original builds. Swan needs goose-treesitter 59313e9da0b9f1cce8df83cabe53ed73fa92345c with pinned submodules via SWAN_TREESITTER_SRC.

## GREED evidence checks

greed.py models the presence contract in shetautnetjer/greed fixtures/c-native/EXPECTED.md. Only combine and main should be present among the four names. This exercises the publication guard on generated inputs. It does not run the whole GREED pipeline or test sizes.

| Check | Clean table | Dropped mul exclusion |
|---|---:|---:|
| Rattle runtime | 16/16 | 1 false acceptance |
| LANG finite model | 16/16 | 1 false acceptance |
| Require both | 16/16 | 0 with one faulty checker, 1 with both faulty |

The combined rule rejects on disagreement. False rejections were not injected. Separately LANG found inspect → revise → publish in the stale model and verified the corrected seven-state model. Rattle used native runtime evaluation with --unproved. No proof or cross-engine timing comparison. The unofficial oh-meh/rattle-unofficial-build 3237c14-1 compiler matched the Boros pin f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0.

## Replay from this directory

Use Python 3.12, zstd, g++ with C++20 and OpenSSL. Run bash smoke.sh for restore and tampering checks (expected truncated archive diagnostic). Run python cost.py with the pinned Boros checkout on PYTHONPATH to reproduce the model and decision table. Run python greed.py with RATTLE_HOME pointing at the toolchain. To regenerate timings run python extra.py and python pack.py 9 16 20 after building. Save to new files to retain recorded observations.
