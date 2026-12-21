# CTX-02 · What should change when evidence changes?
Five fresh sessions reviewed a synthetic four-module Python backend around LANG-01's
integer contract. They chose among executable return expressions or abstained.
This was a constrained repair task. No free-form implementation or production system was tested.

| Starting evidence | Initial | Optional reads | Amendment | Total | Reduction |
|---|---:|---:|---:|---:|---:|
| Tracked repo and fixture | 21027 | 0 | 127 | 21154 | — |
| New-file diffs | 611 | 816 | 127 | 1554 | 92.65% |
| Graphify selection and candidate files | 2915 | 816 | 127 | 3858 | 81.76% |
| Semantic brief | 435 | 816 | 127 | 1378 | 93.49% |
| Brief and five memory cards | 536 | 816 | 127 | 1479 | 93.01% |

All five chose the nine correct executable outcomes and abstained on Delta in both rounds.
The full arm's first final response used a string expression instead of valid JSON.
Four of five were machine-readable on first submission. One format-only retry recovered
the intended choices. No behavioral regressions were observed after that retry.
Each agent updated exactly B, G and I. The converter now normalizes values before merge,
a graph check becomes mandatory in addition to SQLite, and the product cap drops by one.
All agents retained the active cache rule and rejected three stale claims. Repeated sales
speculation still failed to establish a Delta contract. A mirror repeated a discredited claim.

All four smaller arms requested every optional item, including duplicates. This pilot
shows compression relative to the whole repo. It does not show selective retrieval or
a causal benefit of prior lessons. The smallest arm saved only 176 tokens versus the diff.
Every agent ultimately saw the same five cards. All inputs are variants of one scenario.
Use repeated independent task families with priced reads and hidden release changes next.

## Method
One fresh agent per arm with no inherited conversation history. Shared filesystem,
protocol isolation only. Access through reader.py logged keys and content digests.
Agents could choose additional reads before or after the freeze. All reads occurred
before the amendment. Counts sum each delivered payload separately, including the
common problem and optional repeats, using tiktoken 0.14.0 o200k_base. Excludes
shell framing, system and orchestration messages, model outputs, retry instruction,
graph query and preparation costs. These are payload tokens, not billing totals.

The full arm includes historical logs and tests. The diff arm used new-file unified diffs.
Graphify ranked compiler.cpp, checked.hpp and README.md at 4be25d8 for the query
"LANG-01 error units loss2, integer overflow, cache invalidation, source provenance and proof checking".
Those files were read at 02cd501, with the synthetic candidate added outside the graph.
The semantic brief and claim mappings were authored for this fixture, not generated
automatically by DIFF-01. All initial packets shared options.txt.
The grader was built after responses. Negative controls reject every alternative
single executable choice and any guessed Delta unit. These are not independent trials.

## Replay
From repo root, python3 ctx02/grade.py exercises both releases and negative controls.
python3 ctx02/crystal.py emits the reconstructed claim history checked against trace.jsonl.
To rebuild initial inputs use python3 ctx02/reader.py build 02cd501e4ff0c735c072de452a3beeda8d556022 /tmp/ctx02-new
with that revision available in Git. The recorded packet hashes are in receipts.json.
The CI replay checks recorded responses, not new agent runs. record.py is an optional
token accounting tool for the original /tmp/c2 layout. The invalid first expression
is transcribed as inert text. Never execute model-supplied expressions.

## Evidence boundary
The hash-linked trace records a curated interpretation of fixture evidence and observed
decisions. It does not capture hidden reasoning, prove external statements true or
authenticate the author. A superseding event retains its predecessor. Unresolved units
remain unresolved. This experiment uses no Rattle, AnTT, DisCoCat or Cystal runtime.
