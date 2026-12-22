# LANG-04 · Persistent verification for an agent-native language

LANG checks code and the evidence used to justify knowledge claims. This prototype
uses the finite safety dialect only. It persists transitions, never authority to
accept a claim. Boros chooses how to search. It cannot declare a property safe.

## Cloud CPU results

Each timing is the sum of per-edit medians of three separate CLI processes. Times
include launch, parsing, disk reads and digest checks. Each snapshot was saved
once before the trials. Reuse assumes an existing base. Shared machine and OS file
cache, no controlled cold storage. Both strategies stop at the first violation.
The separate exhaustive audit is outside these timings.

| Slice | Fresh | Resume | Boros choices | Best choice per edit after seeing times |
|---|---:|---:|---:|---:|
| 24 dispatch edits | 666.54 ms | 469.65 ms | 404.08 ms | 338.23 ms |
| 12 of those edits seen by agents | 581.05 ms | 362.65 ms | 318.73 ms | 263.11 ms |
| 6 large edits | 17.284 s | 8.395 s | 8.395 s | 5.950 s |

These policy totals replay choices against the same timing table. They exclude
model inference, agent reasoning and training. A one-off verification may not pay
for persistence. The large base took 7.257 s to build and publish, making the
six resumed checks plus setup 15.652 s. Its snapshot was 176,162,127 bytes.
A copy can be regenerated with suite.py. Only a small restorable example is in Git.

The largest reachable graph had 1,081,344 states. Five of six large edits reached
over a million states under exhaustive search. The sixth pruned half the graph.
The large cases contained three failures, including a 20-action counterexample.
Boros always resumed on this scale, missing the speed advantage of two shallow
failures. The two-action violation took 5.54 ms fresh and 564.02 ms resumed.
Do not assume that confidence in extrapolation is justified.

For every one of the 108 development and 30 external cases, both strategies matched
the expected verdict and each other's checked count and shortest trace. Full audits
also compared the entire reachable graph including every successor and invariant
against a clean build. All 15 external unsafe cases were detected. Both engines
use the same native semantics. Analytic state counts were checked for dispatch.
The independent small Python oracle in LANG-03 is a separate regression test.
This is bounded evidence, not a general completeness claim. The native limit is
1,100,000 reachable states and the snapshot limit is 512 MiB. Limit errors are
inconclusive.

## Strategy training and session transfer

[Boros](https://github.com/RattleSolana/boros/tree/09a130a8bb7bd44781cc690d7bc270a6489f7969)
portable CPU classifier, 6 → 12 → 2, 80 epochs. Features describe graph file size,
changed actions, initial conditions, invariant changes, comparison density and
guard count delta. No target verification result enters the features. Labels come
from measured median latency. Grouped by family and worker count, 81 fit rows
and 27 internal validation rows, 20/27 equal to majority. The separate dispatch
family resembles the training barriers. It is a structured extrapolation pilot.
Boros selected the faster strategy on 21/24 and 4/6 large edits. Its per-edit
objective ignores the magnitude of a mistake. Cost-weighted training is worth testing.

Two fresh agents received only 9- and 16-worker models, file sizes, pins and
the strategy description. They froze choices before running resume in 12 separate
processes each. Both returned the same 12 verdicts and evaluated-transition counts.
Each selected the faster strategy 9/12 times but scored 267.39 ms compared with
318.73 ms for Boros at 11/12. F means fresh, R resume, P pass and B bug. Agent
order is n=9 then 16, each in generator order. Shared filesystem, separate contexts.
No GPU, native Rattle replay or actual provider billing measurements.

## Persistence contract

LANG-01/persistent.cpp saves a complete graph including model text, variables and
action columns. Supply a SHA-256 pin from a trusted producer separately. A digest
cannot establish that a producer told the truth. Never use an untrusted file and
its companion digest as authority. Snapshots require matching schema, endianness
and verifier semantics. Change the schema marker when semantics change. Storage
is local Linux files. Transfer both the immutable file and a trusted reference to
resume elsewhere. No automatic account sync.

Same-directory temporary write, file sync and atomic no-overwrite link prevent a
partial snapshot from being published as complete. Checks cover competing writers,
overwrites, empty, truncated, missing, altered and wrong-pin cases. A failed
verification can still produce a valid complete graph, with exit 12 and a witness.
A new process recomputes reachability and safety. No machine power-loss guarantee
or cross-host locking. Retain old files until their pins are retired.

## Reproduce

From lang04 with g++, OpenSSL development headers and Python 3.12:

```sh
bash smoke.sh
dir=$(mktemp -d)
python handoff.py "$dir/demo"
pin=$(cat "$dir/demo/16.pin")
./persistent resume "$dir/demo/16-1.aya" "$dir/demo/16.bin" "$pin"
./persistent audit "$dir/demo/16-3.aya" "$dir/demo/16.bin" "$pin"  # exit 12
```

To use Boros put the pinned repository on PYTHONPATH. Use python auto.py BASE.aya
NEW.aya SNAPSHOT PIN. A rejected snapshot falls back to a fresh verification.
The file inputs should be immutable during checking. Run python report.py to
score the saved results. To regenerate in a disposable checkout:

```sh
for split in train test scale; do python suite.py "$split" > "$split.jsonl"; done
python router.py --scale
python report.py
```

## Candidate adapters

These are tested policy examples. No downstream repository was modified.

- [Swan](https://github.com/shetautnetjer/swan) should tie its semantic evidence to the source revision. swan.aya rejects stale publication.
- [Spread Wings](https://github.com/shetautnetjer/spread-wings) can propose syntactic edges. spread-wings.aya requires separate resolution before promotion to exact.
- [GREED](https://github.com/shetautnetjer/greed) can require independent replay before accepting an observation. greed.aya enforces this small policy. Use LANG for these cross-step rules and consider Rattle for isolated typed computations. No head-to-head Rattle benchmark was run here.

Each safe model passed. Removing the supporting condition produced a reproducible
counterexample in checks.py.
