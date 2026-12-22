# ADE-08 · Refresh evidence on the path actually taken

The ADE-05 CPU harness routed two sets of three hypothesis jobs. A Codex coordinator launched the fresh workers. The board histories record automated checks, with tokens and billing unmetered. The [study](../lang17/README.md) scores inference separately from the following persistent replay.

From lang17 run python ../ade08/refresh.py. Eight processes per condition use a temporary SQLite database for four claims. A source expiration switches the published result from local to remote data. When remote changes again, only chosen and published need updating. A local edit while remote is active needs no work. Trust can change whether the value is published at all.

| Policy | Claim evaluations including initial four | Wrong values across 32 observations |
|---|---:|---:|
| Full replay reference | 32 | 0 |
| Keep original read lists | 16 | 7 |
| Update lists on replay | 19 | 0 |

Wrong observations can include repeated stale results. The finite LANG model in lang17/dependency.aya checked the reuse invariant. Disabling read-list refresh produced switch, replay, edit as a counterexample. The model abstracts one switch. It does not prove the Python implementation. The adapter tracks explicit key reads only. It does not discover implicit time, code revisions or external service changes.

Owner Aya for Khamani. Next test missing instrumentation and real revision changes. Require a fallback when observation coverage is unknown.
