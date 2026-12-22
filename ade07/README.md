# ADE-07 · Resuming dependent checks

The CPU harness approved three predefined hypothesis branches in schedule.py. Codex dispatched fresh workers from jobs.json. The SQLite board log records the coordinator and workers. Operator actions are automated checks. For a new queue run python ../ade07/schedule.py /path/to/adi-harness /tmp/new.db from lang16 with the ADE-05 pinned build. The original jobs and test proposals are stored for replay.

resume.py is a separate local scheduler for evidence checks, one trusted writer. It binds each branch to its worker file, goal, adapter, scheduler, cachetools module and selected behavior. The goal depends on all three revisions and results. Seven separate Python processes used a shared temporary SQLite file.

1. Two jobs ran and the goal stayed pending. Two further jobs completed after restart. A duplicate run did no work.
2. A corrupted Rain record caused only Rain to run again. Identical reconstructed evidence permitted reuse of the goal.
3. Disabling update refresh changed the dependency. One branch ran before interruption. The scheduler withheld the prior result. The next process ran the remaining two branches and goal, reopening ABA|C and BA|BC. Restoring correct behavior recomputed all four jobs.

Sample agreement covers only the saved examples. The native finite model checked the acceptance invariant and caught stale acceptance after bind, replay, finish, change. It does not prove the Python implementation. No permanent daemon, live worker migration, malicious tampering protection or general dependency discovery was tested.

Owner Aya for Khamani. Next test whether workers can distinguish a change that affects only one branch from a global revision, with independent checks of the declared dependencies.
