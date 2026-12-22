# LANG-15 · Functional goals before release answers

The [brief](goal.md) and [protocol](lock.md) predate source retrieval. Three fresh workers selected 72 tests, 48 distinct within their projects. They saw a shared written contract and different emphasis, with no fixes, changelogs or answer keys. Separation was by instruction in a common workspace. Public source exposure in pretraining is unknown.

Independent specifications use Python slicing by index, sorted lists and counts, and a list of keys ordered by recency. Direct execution checked 44 chunk inputs, 120 ordered-list inputs and 1,554 cache histories. All 1,718 unmodified results agreed. This says nothing about inputs outside these bounds. No upstream bug claim.

We then tested nine artificial faults in local adapters. Chunking dropped the tail, emitted a spurious empty chunk or reversed two exact chunks. List tests skipped removal, removed all zeroes or used right insertion. Cache tests changed capacity, skipped refresh on updates or skipped reads. Mutations were designed after proposal submission, without using release fixes. They are illustrative, not an independently randomized blind defect benchmark.

| Strategy | Ranked detections / checks | Reversed detections / checks | Complete clean tasks |
|---|---|---|---|
| Domain order | 9 / 2417 | 9 / 2417 | 3 |
| Proposals | 9 / 65 | 9 / 112 | 0 |
| Boros cutoff | 9 / 34 | 7 / 82 | 0 |
| Boros then remaining domain | 9 / 1735 | 9 / 2375 | 3 |
| Proposals then remaining domain | 9 / 1735 | 9 / 1782 | 3 |

These are retrospective unique candidate calls to first counterexample or exhaustion. Full auditing, feature collection, worker calls and training cost extra. The cheaper proposal-only rows leave clean tasks unresolved. Boros trained only on LANG-14 trajectories, using the prior portable regression settings. One initial proposal precedes the cutoff. Past mistake flags come from LANG-13. New dependency classes count empty, remainder and exact chunks, number of zeroes, and cache operation mix. Reversal was added as a stress test. Both missed defects involved cache recency. For complete bounded verification use all proposals before fallback. The model did not improve that baseline.

## Replay

Use Python 3.12. Extract [toolz](https://github.com/pytoolz/toolz/tree/0.12.1), [sortedcontainers](https://github.com/grantjenks/python-sortedcontainers/tree/v2.4.0), and [cachetools](https://github.com/tkem/cachetools/tree/v5.3.3) tag archives into one directory. Set PYTHONPATH to the Boros checkout named in LANG-14. Decode the LANG-14 archives per its README. Run bash run.sh /path/to/archives then run python verify.py from ../ade06 with the LANG-04 verifier built.
