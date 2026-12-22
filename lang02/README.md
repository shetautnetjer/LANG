# LANG-02 · Native state checking for LANG-01

The new C++20 executable in LANG-01/states.cpp consumes a state dialect of .aya.
The arithmetic compiler is unchanged. TLA-Py runs separately on matching Python models.
Use the native checker for fast feedback within its supported subset. Keep an independent
checker for release validation and retain detailed traces outside the agent prompt.

## CPU pilot

Eight models, three fresh processes per engine and model. Each time is the sum of
eight per-model median wall times. A result-cache miss includes Python startup,
translation, JVM startup, checking and TLA-Py's default cross-check. The warm run
enables the TLC result cache after priming. Python mode runs without TLC.
Native timings include executable startup, parsing and breadth-first search.
Compilation, installation, fixture creation and tokenization are excluded.

| Engine | Suite ms | Source tokens | Default output | Source + default | Source + compact |
|---|---:|---:|---:|---:|---:|
| LANG-02 C++ | 27.985 | 923 | 92 | 1015 | 979 |
| TLA-Py Python | 2386.499 | 1433 | 1872 | 3305 | 1489 |
| TLA-Py cached TLC | 3392.990 | 1433 | 1855 | 3288 | 1489 |
| TLA-Py uncached TLC | 16688.599 | 1433 | 1855 | 3288 | 1489 |

Native saved 16.66 seconds versus uncached TLC and 2.36 seconds versus Python
on these small models. Startup dominates some runs. This does not measure a general
solver speedup. Runtimes were collected on a shared Xeon Platinum 8573C CPU.
TLA-Py modes ran in shuffled order within each trial, native measured separately.
An initial native build overlapped part of the reference run. Use benchmark.sh
to rerun sequentially. Only three repetitions per case.

Token counts use o200k_base on each source and trial-zero CLI response separately.
Default reporting saves 69.1% against TLC, but the native trace omits intermediate
variable dumps, timing and diagnostic warnings. With identical compact reporting
(pass with state count or fail with action names), both use 56 output tokens.
The remaining 34.3% reduction comes from the model language. These are payload
counts, not bills or observed total agent context. No claims about repair success.

## Behavioral checks

| Problem | Safe states | Faulty states | Shortest failure |
|---|---:|---:|---|
| Stale crystal publication | 9 | 11 | read, amend, publish |
| Mutual exclusion | 3 | 4 | two workers enter |
| Duplicate delivery | 4 | 6 | transmit, receive, retry |
| Ten-worker join | 1025 | 1026 | nine finishes, premature commit |

Counts include states beyond the first violation in graph mode. check.py independently
enumerates each Python model, checking the native graph for identical reachable
states, action successors including no-ops, and invariant truth. All 2,088 states
and 22,709 applications matched. summarize.py validates all 96 recorded trials,
including replay of failure paths and shortest lengths on the Python definitions.
All engines passed four good models and rejected four mutants. Models share fixture
design, so parity cannot rule out a shared specification mistake. In the safe
delivery case retry is intentionally idempotent. The Python engine flags its no-op.

## Language boundary

```
state revision=0 pending=-1 trusted=-1
step begin_read * -> pending=revision
step amend revision==0 -> revision=1 trusted=-1
step publish pending==revision -> trusted=pending pending=-1
step discard pending!=revision -> pending=-1
invariant fresh trusted==-1 | trusted==revision
```

Use one state line, named atomic steps, then a single invariant. Right-hand sides
copy an old variable or an int literal. Updates are simultaneous. Use == or !=
without spaces inside a comparison, separate & and | with spaces, and use * for true.
Conjunction binds more tightly than disjunction. All values originate in literals.
Exit 0 means safe, 12 means violation, and 2 indicates an error or the 100,000-state
limit. Diagnostic --graph dumps the entire reachable graph instead of deciding safety.
No liveness, fairness, general Python execution or automatic extraction from programs.

## Replay

From the repository root, run bash lang02/smoke.sh with g++ and Python 3.
Then run lang02/states lang02/models/refresh_bug.aya to see a counterexample.
Fixtures are checked in. Regenerate with python lang02/fixtures.py.

For the comparison install tla-python==0.4.1 and tiktoken==0.14.0 in a virtual
environment on PATH. This run used Python 3.12, Java 21, TLC jar v1.8.0 and GCC 14.2.
Run python lang02/summarize.py after the smoke test to audit the stored samples.
Run bash lang02/benchmark.sh to replace raw samples with new measurements and print
a fresh summary. results.txt retains the pilot summary. Timing arrays follow sorted
model filenames. The standard CPU workflow runs only the native and Python parity
smoke test and does not install TLA-Py.
