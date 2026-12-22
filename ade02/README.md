# ADE-02 · Live Codex board pilot

Two fresh, built-in Codex workers claimed garden and travel on the same ADE-01 SQLite board. Both were running before either submission. Each wrote one LANG-11 fixture and submitted an evidence note. Aya ran fixture checks and recorded automated acceptance. Only then could the third worker claim reviewer, with both evidence notes supplied by the board. It verified the outcomes and submitted limitations. These are workflow decisions, not human release approvals.

The checked-in run.json is an export, not a running service. It carries the event order and fixture digests. Token counts and billing are null. ADE-01 used zero reservations as placeholders for unmetered tasks in this pilot. No usage or financial savings should be inferred. The native workers shared a trusted filesystem and were launched by the session orchestrator. No background queue or external credentials are required to inspect the run.

## Use from this directory

    python session.py init /tmp/new-ade.db
    python ../ade01/board.py /tmp/new-ade.db show

Give each trusted agent its own task and actor label. Use ADE-01 start, submit and accept as documented there. On completion use python session.py export /tmp/new-ade.db to check overlapping claims, both prerequisite approvals and review submission. Export hashes the current fixture files and is specific to this experiment.

worker.py is a separate experimental standalone CLI adapter. Both attempts to launch a nested Codex CLI stopped before any model turn because the local app server could not initialize on a read-only filesystem. No successful CLI claim is included in run.json. Failures retain the task reservation until manually reconciled. This adapter does not enforce provider-side caps, isolate untrusted workers or authenticate operator identity.

## Env-RL assessment

The [Env-RL repository](https://github.com/gke-labs/env-rl) and its [Python client](https://github.com/gke-labs/env-rl/tree/main/clients/python) describe stateful sandbox workers, warm pools and checkpoint/resume. The API is alpha. Keep SQLite as the local control plane and treat a remote sandbox as a replaceable execution backend. A future adapter should map each attempt to a sandbox, send only pinned inputs, park blocked workers, and verify evidence after resume before releasing dependents. Benchmark cold, warm and resumed runs including checkpoint and idle costs. No Env-RL infrastructure was provisioned.
