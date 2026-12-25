# LANG-22 / PTAH-34

This Linux research adapter restores a Ptah C++ session in a new process.
The host keeps the last trusted snapshot digest outside the snapshot store.
A saved decision is historical until a fresh capture, a new epoch and the
SDK's current root check succeed. No deploy or build approval follows.

## What ran

We froze [24 Git pairs](set.json) before inspecting outcomes. Each project
contributes three header changes, two source changes and one ancillary
change, with 48 distinct revisions in all. We held these projects out
of development for this run. This says nothing about model pretraining.
The sample favors shared headers. We used 318 paired translation units
and kept all 24 pairs. A translation unit is one C or C++ source file
considered together with the inputs its compiler reads.

| Repository | Units | Cold ms | Resume ms | Cold with reference ms | Resume with reference ms |
|---|---:|---:|---:|---:|---:|
| Lua | 96 | 166.332 | 105.799 | 293.456 | 237.191 |
| zlib | 90 | 155.827 | 145.410 | 275.708 | 270.611 |
| Zstandard | 72 | 168.595 | 103.679 | 296.395 | 238.966 |
| GoogleTest | 60 | 552.804 | 301.553 | 1063.205 | 811.086 |
| Overall | 318 | 168.052 | 147.299 | 295.522 | 274.910 |

The first comparison timed the second revision with a supplied reference
root. Both lanes launched a new Python host, read committed Git blobs,
discovered dependencies, launched native Ptah and the separate SDK/harness
consumer, and persisted an immutable generation with file and directory
fsync. Restoring and replaying the previous SDK frame are charged to
resume. Cold means a fresh application cache. OS page caches stayed warm.
The first revision is common setup. Token counting, scoring, building the
tools, obtaining the source repos and executing a project build are outside
this timing.

An additional comparison charged a separate clean compiler capture and
full reference calculation on **each** request before launching the host.
The extra reference uses the same compiler and host. It cannot establish
independent source authenticity. The benchmark reproduces these timings
with three alternating samples per mode and reports the median of pair
medians. Resume won 18/24 times with a supplied pin and 21/24 times with
the reference included. Overall median latency fell 12.35% and 6.98%
respectively. Individual wins near the noise floor can reverse. The
first result and follow-up use the same pairs. [Measurements](results.json)
include per-pair samples in nanoseconds.

| o200k_base tokens across 24 pairs | Cold | Resume |
|---|---:|---:|
| Update receipt alone | 271,662 | 11,376 |
| Initial and update receipts | 543,105 | 282,819 |
| Entire local SDK input at the second revision | 333,954 | 346,100 |

The first two rows measure receipt payloads, assuming a peer has the
initial 271,443-token baseline. A fresh local SDK reader must reconstruct
its mirror. Its input includes the work IDs, pins and replay of the prior
receipt on resume. This costs **3.64% more** locally despite much smaller
updates. The wire counts are tokenizer equivalents for machine messages.
No LLM calls, billing or whole-agent token claims are involved.

## What changed and how it was checked

- GCC and G++ generated the dependency rule for each selected unit with
  `-M -MT obj -MF -`. This includes system headers and resolves active
  macro includes. Each unit reads the hashes of its entire input set.
  Cache hits still rehash those files. File membership changes, permitted
  include flag changes or a new toolchain identifier force rediscovery.
  Compiler invocations fell from 318 to 163 during the second capture.
- The full comparator used fresh compiler discovery and the earlier
  in-process full driver. A forward traversal checked affected receipts
  separately from Ptah's invalidation. Every resumed snapshot matched
  the cold checkpoint byte for byte. Root, coverage, cache and scheduler
  checks agreed across 5,451 decisions, including 183 changed records.
- Of 134 affected units, 106 changed indirectly. In a separate comparison
  of GCC `-E -P` output bytes, all 99 changes were caught. Another 35
  units had unchanged output despite input changes, 31 in zlib and 4 in
  Zstandard. That proxy gives 99 true positives, 35 extra checks, 184
  true negatives and zero misses. It cannot establish runtime equivalence.
- A synthetic C++ ELF exercise produced identical executables for 42 and
  an expression folding to 42. Changing a string then produced different
  output and whole-file hashes with identical .text bytes. This is an
  observation on one toolchain. No machine-code theorem was checked.

## Recovery and trust limits

Use one trusted writer and a private local directory. A flushed temporary
file is hard-linked under its digest before syncing the directory. A crash
can leave unreferenced files. Publish the new digest in an independent
monotonic record only after success. A trusted host must bind the prior
digest, parent, scope, epoch, toolchain and new reference root. Losing that
record requires a full baseline. A stale pin replayed with stale policy or
a compromised authority is outside this contract. Tests kill a process
before link publication and reject truncation, rollback with a current
pin, wrong scope, missing headers and bad receipt roots. Power loss and
production pin storage remain untested.

Only regular Git files participate. Two unrelated zstd test symlinks were
omitted. The corpus uses explicit units and relative include directories,
with no ambient project build flags. We do not run project build scripts,
fetch missing dependencies, synthesize missing headers or assume coverage
of generated, untracked or linked inputs. Unsupported Make paths fail.
The host must supply an unchanged system image or rotate the toolchain
pin on drift, including new system include candidates. The experiment
records GCC 16.2.1, its drivers and front ends, and host package versions.
The two simulated inventories share a host. Long dependency chains can
still hit Ptah's existing traversal budget.

## Reproduce

Use the pinned source revisions and build steps in
[revision.yml](../.github/workflows/revision.yml). Run the synthetic
tests with `python3 -O -m unittest -v lang22.test_restart` and the ELF
exercise with `python3 -m lang22.binary`. The tests permit trusted
synthetic strings without a sandbox. Historical captures require
bubblewrap, prlimit and the Linux /usr layout used here. They run only
the installed preprocessor in an isolated namespace. The benchmark needs
Python 3.12 and tiktoken 0.14.0 with o200k_base available.

From the repository root, prepare a private directory in HELD with
set.json and a Git object store for each listed repo under its short name.
All listed commits must be present. Use trusted, inspected local repositories.
Set OUT to the binaries directory, TOOLCHAIN to a current 64-hex host
image identifier, and RUN and AUDIT to new private directories on the
same filesystem. Keep all raw captures local.

```sh
PIN=959c6829cba3443c558293f12e97ce56656e17cc17ddbc4374d5dc00e1f0a9f6
python3 -m lang22.measure "$HELD" "$PIN" "$OUT" "$TOOLCHAIN" "$RUN"
python3 -m lang22.audit "$HELD" "$OUT" "$TOOLCHAIN" "$RUN" "$AUDIT"
```

The original protocol timed the supplied-root case. The live-reference
audit and binary contrast were added afterward. Trial outputs are
machine-specific and timing is descriptive. The next experiment should
separate SDK disk recovery from remote update traffic, exercise changed
build configurations and generated headers, and use independent pins.
