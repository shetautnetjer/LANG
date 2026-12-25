# Decisions

## 2026-12-23 — CPU verification and branch workflow
State: proposed implementation, pending exact-head CI and repository review.

Keep existing CPU verification steps intact; run them on pull requests and pushes to main, edge and review branches. Add the separate nonempty foundation-record check and require both it and the actual CPU job to succeed for the aggregate clean-merge check. A skipped, failed or cancelled prerequisite cannot satisfy the aggregate. Use explicit Bash for the crystal replay pipeline so producer failure cannot be hidden by a successful diff.

Rationale: the existing workflow tested CPU steps but lacked a distinct aggregate acceptance signal. Preserve main as the stable integration target and edge as a proposed integration branch while retaining experiment branches. Do not add access tokens, privileged pull-request triggers, expensive Rattle builds or pretend CPU CI covers CUDA. Branch creation/protection and merge admission are repository settings to be verified independently, not enabled by this file.

The alternative of requiring a document check alone was rejected: documentation presence does not establish implementation correctness. See [baseline run](https://github.com/shetautnetjer/LANG/actions/runs/51200090319) and [README](README.md) for scope and limitations.

## VERIFY-DISPATCH-02 · proposed
Experiment with shared SDK M030 bounded claim replay through an opt-in host adapter instead of duplicating solver logic. SAT premises and UNSAT counterexample plus native agreement are necessary for VERIFIED_TRUE. Inconsistent assumptions and unsupported operations defer. Preserve existing LANG proofs and pinned CPU checks; no effect authority.

## LANG-18 / PTAH-30 · local candidate

Keep the default compiler output stable. Add --mathlib for a separate
integer and intermediate-range proof. Require machine bounds independently
of learned scores. At 12 checks, Boros and the fixed rule each selected
10 of 13 faulty programs. The calibrated threshold selected only four
of them. Maintain proof-enabled Rattle for evidence, incremental unproved
mode for edit feedback only. Fresh and incremental artifacts differed in
all eight pairs, despite matching sample outputs. No authority transfer.

## LANG-19 / PTAH-31 · proposed

Recover the dependency closure and conservative review guard without
importing historical worktrees. Treat typed, versioned equation calls as a
candidate interface for agents. Keep arithmetic, routing and proof of
agreement with a host-supplied reference separate. A routing receipt alone
never validates a computation. Supply an additional original digest pin
for crystal replay. Retain the previous adapter for earlier callers and
test exact blocker identities and reasons. Boros remains advisory because
its initial advantage on abstentions did not generalize to the second set.
Publish complete JSON via a same-directory temporary file and atomic
no-replace link; do not overwrite an immutable result. Explicit UTF-8
on textual inputs avoids locale differences. Reuse the identical
computed claim for matching routes, and retain independent replay.
File publication is not an authenticated storage or power-loss guarantee.
No model promotion, execution authority, compiler default or downstream
interface change.

## LANG-20 / PTAH-32 · proposed

Keep a shared checked integer notation with an optional Ptah target and
a separate host reference implementation. The dialect reduced submitted
source relative to raw Ptah, but did not beat Python or native C++ on
source length. Hardware, IPC and repeated verifier startup affect timing.
Retain C++ for kernels. Avoid replacing the broader language on this pilot.
The resident worker probes private CLI internals for benchmarking only.
Use a separate snapshot per native invocation, reject malformed worker
requests rather than treating them as numerical abstentions, bound pipe
response length and time, and verify resident program content against
pinned authored bodies. Consume the same bytes that were hash-checked,
validate complete record types and receipts, and require output EOF before
publishing. Reuse the LANG-19 immutable publication primitive
while preserving JSON order for LANG-20. This remains a trusted host
benchmark, not a sandbox; new overhead does not revise historical timings.
No SDK dependency on Ptah internals and no merge into a production grammar.

## LANG-21 / PTAH-33 · proposed

Reuse the resident Ptah library for changed-source verification, with a
separate SDK reader and harness scheduler. Preserve the complete reference
comparator. A source edit without direct dependent edits still changes
their receipts. The demo graph is partial, so withhold build certification.
The token experiment measures receipt payloads, not agent cost.

## LANG-21 recovery qualification
Keep the full-closure oracle available for differential tests. Optimize
the forward comparator by memoizing a concrete path to a changed record,
or a completely explored negative; do not replace that reference with
Ptah's reverse invalidation. Keep exact raw blob hashes and verified
commit types. Reuse the shared immutable JSON publication helper. Use
the existing tested formula and framing patches, not new interpreters.

## LANG-22 / PTAH-34 · proposed

Preserve the SDK receipt protocol. Use compiler-reported input sets
and restore a digest-pinned historical session only with fresh checks.
Keep the full comparator and reject absent inputs. Measure local restart
traffic separately from remote receipts. Never infer binary behavior
from dependency or executable hash equality alone.

For recovery, share exact Git commit validation with LANG-21, preserve
non-UTF8 unrelated names as filesystem bytes, and retain the restricted
depfile grammar. Match only trusted /usr loader mappings; no additional
sandbox mounts. The SDK transport is ASCII, so encode once and count
payload bytes before subprocess launch. Retain matched end-to-end timing
definitions instead of retroactively altering the prior experiment.

LANG-23 proposes retaining original goal and artifact pins separately
from candidates. Boros may prioritize checks. The analytic baseline
tied it on weighted conjunctions and is preferable for this case.

Keep the proof fixture source and binary hashes as historical evidence.
Enforce complete four-byte input framing and exact result counts at the
trusted host boundary before claiming a behavioral comparison. Do not
attribute host-wrapper correctness to the proved pure predicate.
