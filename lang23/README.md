# LANG-23 / PTAH-35

A bounded host experiment with a proof-enabled Rattle gate, Ptah C++
comparison and a Boros escalation ranker. No model decision grants
authority. Candidate code never chooses the trusted pins in this fixture.

## Goal preservation

The original Rattle function requires four exact ones. These indicate
matching goal and source, matching whole executable, successful checker
with byte-identical verdict, and passing behavioral replay. The host
owns these facts. The contract covers the pure function. The unconfined
stream wrapper is tested separately. This does not prove the host, C++
implementation, toolchain, input provenance or arbitrary executables.

The original and the paired mutation both completed proof-enabled builds.
The gate executable matched its corresponding verdict byte for byte
in both builds, with no verdict axioms file. The paired mutation replaced
the goal condition with a redundant artifact condition in both the
implementation and the contract. On the Cartesian product of 0, 1, 2
and 255, the original matched 256/256. The paired program passed three
extra rows, including (0,1,1,1). The altered specification is weaker.

The original host pins blocked all eight negative controls, including
a replaced goal alone and that paired change even when its altered
behavior check was granted. The unchanged control matched. These are
scripted agent edits. They test detection under controlled mutations,
not how often real agents drift. Exact source matching is conservative.
Even a harmless edit needs a new approved baseline.

Never run arbitrary agent submissions with this script. It exercises
only self-authored fixtures. Review and preserve the trusted probe,
goal, approved hashes and proof environment outside candidate control.
The probe consumes the outputs of successful local builds. File presence
alone does not certify checker execution. Losing the original pins or
allowing the proposer to change the trusted host defeats this comparison.

## Routing pilot

Boros learned from 480 synthetic weighted replacements for conjunction.
All agree on the endpoint probes. Labels came from comparing all 16
Boolean rows against the original Rattle executable. Evaluation used 240
new proposals with disjoint, larger weight values. A check budget of 120
found 61 of 119 unsafe proposals in seed order and all 119 with Boros.
A deterministic rule also found all 119. There is no measured advantage
over this rule. If slack is at least the smallest weight, removing that
input can still satisfy the threshold. Use the rule on this family.

The ranker is offline. Scoring uses exhaustive labels for evaluation,
not as model inputs. Unchecked proposals remain deferred. Initial, middle
and final checkpoints stay with the run. Reloading and continuing from
the middle reproduced the same model state. The result is limited to
one split and one generated family, with no learned production policy.

## Reproduction

On a provisioned isolated Linux x86-64 host use the pinned Ptah install
from the revision workflow. Supply OUT, PTAH_PREFIX, RATTLE_ROOT and
BAZEL, with the compiler hash and revision specified in prove.sh.
Use a private empty directory for RUN and the local Boros package on
PYTHONPATH. Local Bazel 9.3.1 used its existing dependency cache.

```sh
bash lang23/build.sh
bash lang23/prove.sh "$RUN/original" original
bash lang23/prove.sh "$RUN/paired" paired
python3 lang23/probe.py "$OUT/goalcheck" "$RUN/original" "$RUN/paired"
python3 lang23/learn.py "$RUN/original/bazel-bin/gate" "$RUN/model"
# Negative control. Inspect the proof failure before interpreting it.
bash lang23/prove.sh "$RUN/broken" broken
```

The broken variant changes only the implementation. A build failure for
unrelated reasons is inconclusive. Hosted CI exercises the comparator
using synthetic bytes only. The Rattle and learning lanes run separately
on a provisioned host. No compiler binaries or weights are shipped.
