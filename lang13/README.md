# LANG-13 · When is another test worthwhile?

Keep Boros advisory. The predefined regressor missed all four historical behaviors. A cost-weighted follow-up matched a one-test shortcut on accuracy and lost two when the order changed. The simpler single worker caught all four both ways.

Three fresh Codex workers got the same [brief](brief.md), old source access by instruction and no release answers. The [plan](plan.md) was committed locally before dispatch. These are new repositories for this comparison, held out one entire project at a time for Boros. These public fixes could appear in foundation-model training. Workers shared a filesystem without enforced isolation. The coordinator selected affected APIs and representations up front, making this targeted regression generation, not blind whole-project discovery.

| Strategy | Ranked hits / 4 | Pairs on old + control | Reversed hits / 4 | Reversed pairs |
|---|---:|---:|---:|---:|
| Smoke | 0 | 4 + 4 | 0 | 8 |
| Ordinary deterministic inputs | 0 | 16 + 16 | 0 | 32 |
| Coral alone | 4 | 8 + 22 | 4 | 34 |
| Two workers must reproduce | 4 | 12 + 58 | 4 | 82 |
| Deduplicated union | 4 | 8 + 40 | 4 | 55 |
| Boros at 0.5 | 0 | 4 + 4 | 0 | 8 |
| Exploratory first proposal only | 4 | 8 + 8 | 2 | 16 |
| Exploratory 10x positive weight | 4 | 8 + 12 | 2 | 22 |

Each target gets a smoke test. Agent inputs are interleaved by rank within target, stable in coral, lime, iris order. Majority counts two workers even on identical proposals. All three led with the same input per target. A pair compares a historical observation against the next release. Control costs simulate fixed against itself by reusing the recorded result. This makes false alarms impossible by construction. Reversal flips the interleaved pool before deduplication. Ordinary inputs stay fixed. Costs are replay counts from 70 collected pairs, including 54 worker proposals. No savings in calls, tokens or wall time established. Ordinary inputs are weak baselines, not upstream test suites.

## Evidence and data

- [Click 8.1.7 to 8.1.8](https://github.com/pallets/click/compare/8.1.7...8.1.8) issues 2500 and 2632. Help omits an empty string or shows the wrong default for a flag with a context override.
- [packaging 24.1 to 24.2](https://github.com/pypa/packaging/compare/24.1...24.2) issue 794. Strict inequalities with prerelease boundaries incorrectly report prerelease handling.
- [more-itertools 10.5.0 to 10.6.0](https://github.com/more-itertools/more-itertools/compare/v10.5.0...v10.6.0) strict is_sorted raises TypeError on less-than-only objects. This is a compatibility improvement. Count it separately if restricting analysis to confirmed defects.

[pairs.jsonl](pairs.jsonl) records exact inputs and returns or exception types. [Training archive](train.jsonl.gz.b64) decodes with base64 -d train.jsonl.gz.b64 | gzip -dc. The 1,336 rows come from 32 shuffled orders of four targets plus matched controls. They are highly dependent. Each fold excludes every row from its evaluation repo before fitting. Never randomly split individual rows. [decisions.jsonl](decisions.jsonl) contains 87 potential decisions including counterfactual steps after a stop. Only x is fed to the model, in order of checks completed, unique candidates left, fraction completed and worker support for the next input. Benefit labels whether any remaining proposal exposes a difference. The portable Boros regression score is uncalibrated. Training includes many negative steps because control sequences run to exhaustion. Repeating positive rows ten times explores that imbalance after seeing the primary failure. Identical progress features for clean and failing cases prevent distinguishing them before a hit. Next test whether independent branch coverage or changed contracts add predictive information on untouched repositories.

## Replay

Python 3.12, [Boros](https://github.com/RattleSolana/boros/tree/09a130a8bb7bd44781cc690d7bc270a6489f7969) on PYTHONPATH. In this folder optionally run bash fetch.sh to rebuild observations from tags. Run python study.py then python ../ade04/check.py. The model and report hashes in results.json cover each fit. The scored outputs, decisions and pairs reproduced byte for byte on this host.
