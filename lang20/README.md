# LANG-20 / PTAH-32 · Should LANG be a Ptah math dialect?

**Keep the notation optional.** A single parser can target a checked host
interpreter and the existing Ptah evidence language. The notation saves
writing compared with raw Ptah. C++ and Python still do these jobs with less
source, and the host path stays useful for cheap previews. No existing
compiler, policy, SDK or Ptah binary needs to change.

## A public example

```text
require a >= 0
require b >= 0
require c > 0
let total = a + b
return total / c
```

Inputs a, b, c and d are signed i64. Division truncates toward zero.
Every evaluated intermediate must fit, even if its result is unused.
Arithmetic includes +, -, *, /, unary minus and three small expansions.
The forms rem(x,y), muldiv(x,y,z) and net(x,y,z) compute x-(x/y)*y,
(x*y)/z and x-y-z respectively. Use one comparison per require.
A false guard, zero divisor or overflow withholds the result. Invalid syntax
raises an error. No loops, general calls, external effects or unit inference.
This experimental integer subset sits beside LANG-19's exact rational calls.
It does not translate all of LANG-19 or implement a new Ptah grammar.

```sh
python3 - <<'PY'
from lang20.dialect import parse
p = parse("require c > 0\nlet total = a + b\nreturn total / c")
print(p.run([4, 5, 3, 0]))   # 3
print(p.ptah())             # ordinary ptah 1 program
PY
```

## What ran on a Ryzen 9 9950X3D CPU

Six isolated one-shot authors saw the same 12 synthetic English tasks.
The six math tasks included Bayesian updating, discrete expectation, a
progression, linear equations, tiered billing and tiling. Six code repairs
covered clock conversion, image stride, ring indices, storage allocation,
bit extraction and midnight wraparound. These are bounded function repairs,
not multi-file software projects.

A separate author created the tasks and key. Source was frozen before test
inputs were transferred. Outputs were recorded before scoring. Another
checker recomputed all 192 references. Isolation used task instructions
with a shared scratch filesystem, not a security boundary. Each task had
12 numeric and four invalid cases. Each primary implementation passed
96/96 math and 96/96 code decisions, including all 48 deferrals.

| Path | Source tokens | Median tokens/task | Execution µs | With common audit µs |
| --- | ---: | ---: | ---: | ---: |
| Native C++20 | 731 | 63.5 | 7.67 | 921 |
| Python 3.12 | 582 | 50.5 | 9.04 | 923 |
| C++ with Cognitive SDK | 749 | 63.5 | 9.74 | 926 |
| Ptah v1 | 3,885 | 140 | 686.14 | 1,605 |
| LANG host + Ptah | 1,409 | 74 | 14.44 | 931 |
| LANG lowered to Ptah | 1,650 | 75 | 681.57 | 1,597 |

**Tokens.** tiktoken 0.14.0 o200k_base on each submitted solution body,
including comments. The prompts added 1,049 shared tokens per arm.
Exclude wrapper code, predeclared observations, generated Ptah, author
instructions, reasoning, tool traffic and retries. These counts describe
source cost only. The two LANG variants have the same notation. Their
different token totals reflect different authors. One tiling task alone
used 1,851 Ptah tokens, 742 dialect tokens and 37 C++ tokens. Without
that task the dialect used 908 versus 2,034 raw Ptah tokens.

**Timing.** Warm line workers, shuffled case/arm order, three timed
repetitions. Median over the 144 common correct numerical cases of each
case's median request round trip, including IPC. The last column adds
one separately timed contract-3 replay per case before taking the median.
It estimates a pipeline, not simultaneous end-to-end measurement. Building,
authoring, warmup and reference generation are excluded. The SDK arm uses
real CognitiveOperators::compute with precision checks and ordinary C++
where needed. Its double-based operators cannot represent all i64 inputs.
Two tasks used native C++ alone. The clock tests included values above
2^53. Operationally small differences among the fastest arms may be noise.

**Invocation matters.** Ptah and lowered LANG invoke the native CLI per case
including snapshot I/O and evidence construction. The other paths keep a
worker alive. In a separate crossover the resident native process compiled
each program once. Native Ptah took 43.39 µs, lowered LANG 40.66 µs and
the bridge author's source lowered to Ptah 41.93 µs. All 576 native records
matched the CLI, including verdict and receipt. This probe includes private
CLI implementation details at a pinned revision. It is not a supported
library ABI. No claim about GPU, kernel-only performance or model latency.
The common audit alone cost about 0.91 ms. Its separate launches dominate.

**Control for authorship.** Executing each LANG author's source through
the other backend produced zero disagreements in 384 paired decisions.
The authored dialect is about 58% shorter than the handwritten Ptah here.
There is no token advantage from changing the backend of identical source.
These observations do not establish general superiority from a dozen tasks.

## Negative results and evidence limits

The first warmups failed because the snapshot writer placed the value in
the revision field. The corrected writer pins a separate revision. No
submitted solutions changed. A later adversarial test found two cases the
pilot missed. An unused division by zero and an unused multiplication
overflow blocked the host but escaped the original lowering. Ptah follows
output dependencies. The compiler now guards terminal unused expressions
so a missing calculation propagates. All 24 pilot translations were
byte-identical after this change. The rerun reproduced 4,608 timed answers
across six primary and two crossover paths. The table uses the rerun.

A native yield is scoped to its evidence. A separate Ptah contract compares
the proposed i64 and digest with a pinned reference, binding task, arguments,
arm, source, oracle and result. The digest distinguishes deferred from numeric
zero. A matching abstention has a decision receipt only. The host holds both
inventories. Neither check authenticates the source, proves a general program,
or establishes that an agent knows the correct answer without an oracle.

**After the pilot**, a different reference author supplied 288 new boundary
cases with no input overlap. Each arm matched 144 valid cases and 144
invalid ones. These extra cases reuse the same task definitions. They
are a stress test rather than an additional set of unseen problems.

## Reproduction

The public smoke test covers six routes, both crossovers, an in-memory
probe and native audits. It uses fresh toy data. Private authored bodies,
holdouts and traces are excluded. The workflow builds the pinned dependencies
and runs these commands on each pull request.

```sh
# From the LANG repository root with Python 3.11+ and GCC.
# SDK and P point to checkouts at the revisions below.
# SDK 9341117924bdcc7977d92977dac0e041817b4aeb
# Ptah 94c480c3e51a437881c97c24888e61e266dc192b
build=$(mktemp -d)
export SDK SDK_BUILD="$build/sdk" RESIDENT="$build/resident" PTAH="$build/ptah/ptah"
cmake -S "$SDK" -B "$SDK_BUILD" -DCMAKE_BUILD_TYPE=Release -DCOGNITIVE_SDK_BUILD_TESTS=OFF
cmake --build "$SDK_BUILD" --target adi_cog_core -j2
cmake -S "$P" -B "$build/ptah" -DCMAKE_BUILD_TYPE=Release -DPTAH_BUILD_TESTS=OFF
cmake --build "$build/ptah" --target ptah -j2
g++ -std=c++20 -O3 -DNDEBUG -I"$P/src" -I"$P/include" lang20/resident.cpp \
    "$build/ptah/libptah_core.a" -pthread -o "$RESIDENT"
test -x "$PTAH"
python3 -O -m unittest -v lang20.test_dialect
python3 -m lang20.smoke
```

For the original private run, use the input layout in bench.py and the
checkpoint manifest. Only compile trusted and reviewed source in an isolated
workspace. The benchmark is not a sandbox. Use fresh output paths, and
record the prediction file's SHA-256 before admitting the key.

```sh
python3 -m lang20.bench "$ROOT" "$RUN"
python3 -m lang20.score "$ROOT" "$RUN" "$PIN" "$AUDIT"
python3 -m lang20.report "$RUN/predictions.json" "$AUDIT"
python3 -m lang20.warm "$ROOT" "$RUN" "$RESIDENT" "$PIN" "$WARM"
python3 -m lang20.stress "$ROOT" "$STRESS_PIN" "$BOUNDARY"
```

Next test the cost of persistent contract replay under repeated revisions,
with per-request inventory validation and no stale-result reuse. Keep the
host implementation as a differential reference while the language evolves.
