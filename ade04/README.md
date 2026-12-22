# ADE-04 · Stop recommendations stay reviewable

[Board history](events.json) from the local ADE-01 SQLite board shows three fresh Codex workers and a dependent scoring task. The coordinator accepted proposal jobs after running all inputs. Operator means automated review. Zero token and currency entries mean unmetered. The board ran in the shared cloud workspace. Policies in [LANG-13](../lang13/README.md) replay the same proposals offline.

Run python check.py to audit the recorded dependencies, training archive and decision replay. The route function maps low scores with tests left to unresolved, differences to review and empty queues to pool exhausted. It does not authorize releases or control a live daemon. The original board implementation remains unchanged.

Owner Aya, intended reader Khamani. Decision from this run is to keep verification independent of ranking. No automatic clearance. Before testing a session store, retain only approved, redacted evidence such as task, revision, action, cost, outcome and supporting test ID. No raw conversations sent to Hindsight.
