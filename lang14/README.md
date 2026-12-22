# LANG-14 · Stopping under incomplete evidence

Three fresh Codex workers received the same [brief](brief.md) without sources or labels. Each proposed eight inputs per API. No filesystem isolation or guarantee about pretraining. We collected 96 proposals and 12 hand-selected probes across three versions each, 324 CPU executions. Each Boros fit excluded all data from the evaluation project. This is a small historical replay, not a prospective estimate of agent inference savings.

| Policy | Ranked hits and checks | Reversed hits and checks |
|---|---|---|
| First only | 2/4 in 16 | 2/4 in 16 |
| Entire deduplicated pool until difference | 4/4 in 106* | 4/4 in 76* |
| 4 progress features | 2/4 in 68 | 3/4 in 63* |
| 6 adding traced lines | 2/4 in 49 | 3/4 in 52 |
| 8 adding dependency classes | 2/4 in 48 | 4/4 in 46 |
| 10 adding prior misses | 3/4 in 69 | 4/4 in 68* |
| 10 plus required checks | 4/4 in 78 | 4/4 in 74* |
| Required checks alone | 4/4 in 20 | 4/4 in 20 |

A star indicates one later control alert. natsort 8.1.0 changed path suffix handling per [release notes](https://github.com/SethMMorton/natsort/blob/8.1.0/CHANGELOG.md). A difference warrants investigation. It is not a verdict that the newer version is wrong. Counts include four controls and four historical versions per order. One check compares a candidate output with the fixed release. Agent costs, training and reference generation are excluded. Required probes were chosen with knowledge of fixes and have a large information advantage. They show the value of retaining known regressions. They do not establish discovery performance.

## Data and replay

[collect.py](collect.py) lists extracted GitHub tag directory names and examples. Sources are dateutil/dateutil 2.8.1, 2.8.2, 2.9.0.post0 with benjaminp/six 1.17.0, SethMMorton/natsort 8.0.1, 8.0.2, 8.1.0, mahmoud/boltons 23.1.1, 24.0.0, 25.0.0 and jquast/wcwidth 0.2.12, 0.2.13, 0.2.14. Targets are inconsistent time separators, dot paths, empty mapping updates and Hangul Jamo display width. Trace entries hold input then old, reference and control result with file-line IDs. Each first row is smoke, next two are required, rest are interleaved worker proposals.

Run the following from this directory for archived replay on Linux with Python 3.12 and the LANG-04 verifier built.

```sh
for f in *.json.gz.b64; do base64 -d "$f" | gzip -dc > "${f%.gz.b64}"; done
(cd ../ade05 && python replay.py)
```

Optionally regenerate with python collect.py /path/to/extracted-tags then python study.py with RattleSolana/boros 09a130a8bb7bd44781cc690d7bc270a6489f7969 on PYTHONPATH. 878 correlated training rows from 12 permutations and 166 potential decisions. The label is a later difference in the remaining pool. Positive rows repeated ten times, regression cutoff 0.5, sixteen verified portable fits. Feature order in study.py. Coverage is distinct executed library lines and latest gain, not a complete branch metric. Dependencies are hand-defined input classes exercising helper behavior, not inferred call graphs. History is a frozen indicator for empty and nested shapes from reversed LANG-13 mistakes. No online updates. Per-project split prevents row overlap across outer evaluation folds. The gain on ranked inputs cost 21 extra checks versus eight features. Treat the learned decision as advice.
