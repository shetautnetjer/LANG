# ADE-01 · An agentic development environment for ADI OS and Linux

Start with a goal and its acceptance test. A human should be able to see what changed in behavior, why an agent is blocked, how much work is reserved and where a decision is needed. Source, logs and diffs remain available for investigating failures or reviewing high-impact changes.

This first component is a local SQLite task coordinator using the Python standard library. It works independently from LANG-10. Workers pull assigned tasks through the CLI. No model calls, automatic agent spawning, remote control or billing integration are included.

## Try a local board

From this directory, run python3 test_board.py for a disposable simulation. The example below creates a separate board. Budgets are illustrative integer token counts and cents. Set each task cap per attempt.

    python3 board.py work.db init 30000 600
    python3 board.py work.db add map swan 5000 100 "Resolve entry points"
    python3 board.py work.db add trace observer 7000 150 "Record baseline file reads"
    python3 board.py work.db add verify lang 6000 130 "Replay deletion cases" map trace
    python3 board.py work.db start map swan
    python3 board.py work.db start trace observer
    python3 board.py work.db show

A worker submits measured usage and evidence. An operator reviews the outcome. A blocker returns to the worker with a recorded decision.

    python3 board.py work.db submit map swan 3100 70 "Four callees. Evidence in observations.json"
    python3 board.py work.db accept map operator "Reproduced all four"
    python3 board.py work.db block trace observer 1500 40 "Missing reader coverage"
    python3 board.py work.db return trace operator "Collect every baseline read again"
    python3 board.py work.db start trace observer
    python3 board.py work.db submit trace observer 3400 80 "Eight reads. Evidence in observations.json"
    python3 board.py work.db accept trace operator "Confirmed eight dynamic inputs"
    python3 board.py work.db start verify lang
    python3 board.py work.db history

## What the coordinator enforces

- Adding a task requires existing prerequisites, preventing cycles. Independent workers can start concurrently. SQLite serializes reservations.
- Starting a task returns accepted upstream evidence notes and operator guidance. Only accepted tasks release their dependents.
- A task reserves both budgets before starting. Submit or block replaces that reservation with reported usage. Retries retain cumulative cost. Over-cap submissions are refused and the reservation remains active.
- The event log records handoffs, blockers and decisions. Workers should share artifact references, never private chat or credentials.

## Before connecting real agents

This is a trusted single-host prototype. Actor names are labels supplied on the command line. Operator checks do not authenticate a person. A worker with filesystem access could change the database. Model adapters must enforce caps at the provider boundary. Usage is self-reported. Running jobs have no automatic lease recovery, cancellation or overrun reconciliation yet. Tests cover two concurrent connections and dependency gating on this Linux host. ADI OS integration and portability tests are pending.

Next, connect a sandboxed worker adapter with authenticated decisions, leases, immutable evidence references and real usage accounting. Build the review screen around outcomes, missing evidence and cost to resolve. Keep a route to source-level inspection for exceptions.
