# LANG-08 · Verification routing on Swan and Spread Wings history

Keep deterministic incremental verification for trusted warm snapshots. Boros selected that path in every held-out case, adding 13.0% overhead relative to calling it directly. No production defaults changed.

## Corpus and limits

GitHub first-parent history ending at Swan a6f355a6c79f559286a1a2d3e84f694d8a15e680 and spread-wings 78510a06f47ffd3e54dbf19885a472b7660e85fd. Twenty snapshots per project, 38 transitions, plus all 20 second-parent snapshots. The 60 compressed archives are pinned by SHA-256 and checked for matching archive commit IDs. No archived source was executed. This measures file-level crystals for regular files and symlinks, including modes. Submodule contents, empty directories, behavior, semantic dependencies, and build correctness are outside this map. The history is real. Candidate faults are controlled mutations, not claims about bugs committed upstream.

A crystal binds a path to a content digest. An external anchor binds the parent revision and sorted map. The incremental verifier checks the anchor, compares parent and new bytes, reuses unchanged digests, hashes changed entries and reconstructs keys from the resolved snapshot. A damaged parent map falls back to full. The benchmark assumes trusted immutable source snapshots and trusted anchors established at ingestion. The learned model cannot approve a candidate. Deletion invalidates a binding in the new map and preserves history.

## Held-out result

The first 12 transitions in each repo were development data. Boros portable CPU regression used 19 for fitting and five for internal validation. It predicts log(full time / delta time) from two file counts, two sizes, and a merge flag. The seven newest transitions per repo were held out. Times sum per-transition medians across 21 measured randomized interleavings after two warmups. In-memory CPU comparison includes feature extraction and inference for Boros, map construction and equality for all paths. Excludes network, archive loading, creating the trusted parent, training, model loading and running application tests. Model training timings use 11 alternating runs.

| Milliseconds | Full | Always incremental | Boros |
|---|---:|---:|---:|
| Swan | 31.844 | 8.715 | 9.732 |
| Spread Wings | 2.712 | 1.779 | 2.123 |
| Total | 34.556 | 10.494 | 11.855 |

Seven actual merges were held out. All three strategies accepted all 14 correct maps and rejected all 244 incorrect candidates against the same full reference. Per snapshot we reconstruct the trusted result once and compare candidates against it. There were 87 stale values, 80 missing additions, 35 resurrected paths, 14 missing unchanged paths, 14 corrupted values and 14 old trees. These mutations share underlying snapshots. Zero observed misses is no guarantee for other bugs.

## Independent checks

merges.py separately checked both parents of all 20 real merges. Using the left parent unchanged failed 20 times, the right parent twice, and a right-biased union three times. One resolved file differed from both parent versions. In [Swan e21b35f](https://github.com/shetautnetjer/Swan/commit/e21b35f2a37f6cec2f72f64a9256b19acf33eb01) the union resurrected rust/src/serve_forward.rs. Only one recorded merge deleted a first-parent path. The other 34 deletions were in [Spread Wings 8e919e6](https://github.com/shetautnetjer/spread-wings/commit/8e919e6fb7bfe320cf3a084b19a13fad3fa85d0d). Treat moves as deletion plus addition. No generalization to deletion-heavy merges.

Three fresh agents worked separately. One compared original and patched Swan maps with lost root or scan metadata. Another compared Spread Wings update and clean indexes across parent deletion and restoration. Both original indexing modes agreed on a wrong self-link. The patched route returned parent, unlinked, parent. regression.py reproduces both independent known-answer probes on built binaries. They are separate from routing and timing. The third agent found an empty-tree crash in the fault generator, fixed and covered by last-file deletion, recreation and empty-to-empty tests. These checks do not establish complete semantic invalidation.

## Replay from this directory

Use Python 3.12 and RattleSolana/boros 09a130a8bb7bd44781cc690d7bc270a6489f7969 on PYTHONPATH. Supply an absolute cache path. GitHub archive downloads need network on first run. A regenerated archive may require independent content verification before repinning.

    bash check.sh /tmp/archive8
    python replay.py /tmp/archive8 > new-timings.jsonl
    python compare.py /tmp/archive8 > new-results.json
    python regression.py SWAN_ROOT ORIGINAL_SWAN PATCHED_SWAN ORIGINAL_WINGS PATCHED_WINGS

python train.py retrains from timings.jsonl and replaces the local model artifacts. Probe builds used the two main heads above and Swan 05fedba3ec820e9b08a54dff097d34b87bca4ec3, Spread Wings 491f3cfbfa8b8dd88ba553ca916416d77a1c04f1. Next test invalidation of unchanged callers after a dependency disappears, including actual type and behavioral checks.
