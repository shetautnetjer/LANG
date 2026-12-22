# LANG-03 · Incremental finite-state safety checks

A native C++ session keeps one transition crystal per action. Each stores the parsed
source tokens and a column of successor IDs indexed by exact input state. A column
is reusable only under the same variable layout and identical action tokens. A renamed
or edited step loses its column. A removed step disappears. A new state triggers lazy
evaluation of missing entries. Hash table collisions are resolved by full state equality.

Every revision starts breadth-first traversal from its current initial state. It rebuilds
the reachable set, tests the current invariant on every reachable state, and constructs
new shortest-path parents. Cached states left behind by a repair are not counted unless
reached again. This is edge reuse, not reuse of old safety verdicts. The graph lives
in memory for one invocation. Above 150,000 retained states the next revision starts
fresh. Exceeding 100,000 reachable states in a revision stops with an inconclusive error.

## Results on the cloud CPU

Three trials per revision, summed medians in milliseconds. The first row includes
cold builds. Other rows count only subsequent edits.

| Scope | Full graph | Incremental | Full until first issue | Full / incremental | Transition reuse |
|---|---:|---:|---:|---:|---:|
| All 30 models | 3528.33 | 980.00 | 3031.40 | 3.60× | 83.98% |
| All 27 edits | 3110.86 | 503.42 | 2507.03 | 6.18× | 94.03% |
| 16-worker join | 1074.87 | 107.03 | 923.05 | 10.04× | 97.09% |
| Publication with 13 worker flags | 1258.44 | 237.58 | 1011.04 | 5.30× | 94.49% |
| Delivery with 14 acknowledgements | 777.55 | 158.81 | 572.95 | 4.90× | 89.84% |

All six seeded unsafe revisions were detected, with no false positives. The largest
graph had 90,112 reachable states. For every trial audit mode compared ordered
state vectors, every labeled successor including no-ops, invariant truth at each state,
verdict and shortest witness against the same engine with an empty cache. It also
checked the witness against a fresh early-exit search. These share parser and semantics.
Separate checks compared 30 smaller models against LANG-02 and 256 seeded revisions
against a Python oracle (137 failing). No guarantee beyond these tests.

The suite includes reordering, weakened guards or incorrect retry handling, repairs,
added cycles, invariant changes, removal and restoration of actions, and initial-state
changes. The last edit returns to a previous model. Workers increase the reachable
state space with repeated structure and mostly local changes. For shallow failures
a fresh early-exit search is preferable. The six failing models took 123.74 ms with
early exit versus 196.73 ms incrementally. The native incremental path finishes the
graph even when a bug is already known.

## Context and evidence

The 27 edits used 10,045 tokens for full source plus model ID and verdict, versus
3,632 for exact line patches plus both parent and model IDs and the same verdict
(63.84% saved). Including base models gives 11,156 versus 4,743 (57.48%).
With only verdicts in context both use 162 tokens across edits. This is a transport
choice available to either engine. Counts use o200k_base, one text payload per revision,
excluding framing, instructions and timing logs. The receiver must have the correct
base outside the prompt. On mismatch fetch a full model before applying changes.

Each line of receipts.jsonl links a revision to its parent by SHA-256. A patch entry
is either a literal new line or a zero-based [start, length] range in the parent.
report.py reconstructs and checks every model against its digest and generator.
The invalidated list identifies changed action definitions, including removed names
prefixed with a minus. Reordered steps can reuse columns. New states can require work
even with no invalidated names. A digest establishes content identity only.

## Reproduce

From the repository root run:

```sh
bash lang02/smoke.sh
bash lang03/smoke.sh
cd lang03
./incremental --audit ../lang02/models/refresh_{ok,bug,ok}.aya
python3 report.py
```

Normal mode returns exit 12 if any revision fails safety. Audit mode returns zero on
agreement even for known-bad cases. Both return 2 for errors. No Python runtime is
needed by the C++ checker. Use python bench.py with tiktoken 0.14.0 for new JSONL
measurements. The smoke test uses four workers and needs no tokenizer.

GCC 14.2, C++20 -O3. Timers cover parsing, cache preparation and graph verification.
They exclude source I/O, process launch, comparison, tokenization and receipt generation.
Full checks start from an empty graph. Full and incremental order alternates by
revision. Early exit runs last. Timing variance is expected on shared compute.
This pilot is limited to the LANG-02 finite safety dialect.
