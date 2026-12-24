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
