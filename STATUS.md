# Current checkpoint

## Foundation status: shared project-record freshness gate

- Purpose: Require the canonical Foundation checker in the existing foundation job so substantive PR changes need a new or revised structured status entry, preserving existing record requirements and native verification gates.
- Evidence: The proposed read-only policy checkout is pinned to cognitive-sdk [945979e](https://github.com/shetautnetjer/cognitive-sdk/commit/945979ea62515861883ba5fb7d825488b5bfa9bd); the repository checkout retains exact PR parent validation, fixtures run from a separate policy checkout, and candidate CI remains pending review.
- Next action: Verify the exact-hosted candidate, inspect checks and independent fixtures, then promote only after independent review and current required CI; this gate does not establish semantic accuracy or release readiness.

## Current verified state · 2026-12-27 UTC

Owner: Shetaut Netjer; maintainer: Khamani. [LANG-25 promotion #15](https://github.com/shetautnetjer/LANG/pull/15) merged December 25 into main [f98ea3f](https://github.com/shetautnetjer/LANG/commit/f98ea3f0357dee30aa57897fe5eea29f185e289c). At this source audit, edge [47cd012](https://github.com/shetautnetjer/LANG/commit/47cd01280fd280aae6b7f414bf03ed2ac5f822ac) has identical file contents and is one promotion commit behind. The exact main hosted runs passed all five jobs: [CPU foundation, verify and clean-merge](https://github.com/shetautnetjer/LANG/actions/runs/51758600063), [verification adapter](https://github.com/shetautnetjer/LANG/actions/runs/51758600031), and [revision replay](https://github.com/shetautnetjer/LANG/actions/runs/51758600037).

- [v0.1.0-alpha.1](https://github.com/shetautnetjer/LANG/releases/tag/v0.1.0-alpha.1) is the published experimental source release at [3410037](https://github.com/shetautnetjer/LANG/commit/3410037ef6be7ad7373ca1d149bed70b584d8321). The audited main contains seven newer commits; those changes are not part of that tagged archive.
- [LANG-25](lang25/README.md) is a controlled Linux inventory-replay experiment using pinned Ptah, SDK and harness revisions. It does not establish a general-purpose compiler, external authority authentication, native Alien compilation, CUDA validation, or downstream learning efficacy. The synthetic replay and previous proof results remain bounded to their inputs and stated contracts.
- Next: qualify a candidate CPU source package on its exact revision, with fresh replay and documented toolchain; publishing remains a separate maintainer decision. Historical entries below retain their original scope and test status.

## 2026-12-23 — LANG-01 clean-merge setup

State: CI and project-record proposal pending exact-head hosted verification and repository review.

Baseline: [2afdb17](https://github.com/shetautnetjer/LANG/commit/2afdb1796b5337549f5e777221dce271e075402c).
The [baseline CPU Actions run](https://github.com/shetautnetjer/LANG/actions/runs/51200090319) succeeded, including setup/check, Alien stage-zero, benchmark and CTX-01/02/03 steps. Existing README records a prior [Alien run](https://github.com/shetautnetjer/LANG/actions/runs/50899723035) with 128 matched cases and 124 mutant disagreements; these are archived observations, not a new run.

Scope: preserve the existing tests, label aggregate acceptance explicitly, check required project records, and support development and review branch CI. Historical experiments remain on their original branches.

Blockers and limits: native Alien compilation is unconfirmed; formal Rattle verification is outstanding; the optional Rattle smoke path was previously tested only with a missing compiler. No CUDA validation is in scope. Lean verifies the stated mathematical identity, not the compiler/runtime binary.

Next action: verify the proposed exact-head jobs, review and merge the change through the authorized repository process, then confirm edge and required checks are configured separately. Do not claim protection or successful promotion from the existence of this file.

## VERIFY-DISPATCH-02 · optional replay candidate
The bounded implication replay adapter and its tests against the reviewed SDK and real Z3 5.5 passed locally. Existing pinned CPU suite requires Lean 4.19.0 and Z3 4.13.3; that exact local toolchain was unavailable. Require the existing hosted CPU/clean-merge gates and separate adapter evidence before integration. No compiler, language grammar or license change.

## 2026-12-24 · LANG-18 / PTAH-30 · local review candidate

Aya owns implementation. Project owner reviews acceptance. Starting point
2eb659ef6fe616288cc8c1e56b258690bdda8c59 on top of edge 63dcb7e6.
See [run instructions](lang18/README.md). Local Linux CPU verification
passed with Lean 4.19.0 and Z3 4.13.3, plus the previous bounded SDK replay
with Z3 5.5. The earlier missing-toolchain observation is superseded.
The first Mathlib output-only proof left three intermediate overflow cases
uncovered. All three were caught after adding SSA bounds. On 24 synthetic
programs, Z3, extended Mathlib and the guarded route each matched all 24
independent reference decisions. Ptah replay reproduced 135 matching decisions
and nine withheld across all arms. The receipt sources share one host.
No remote CI, production deployment, general compiler correctness or model
promotion is claimed. Next step is review of the patch and a fresh holdout
with independently signed inputs before broader integration.

## 2026-12-24 · LANG-19 / PTAH-31 · review candidate

Aya owns implementation for project-owner review. Based on LANG edge
79692afced0e31332b65290bb7d7302d2a49b2bc with unmodified Ptah 94c480c3.
See the [adapter, commands, inputs and pilot limits](lang19/README.md).
Local public checks passed on 60 exact arithmetic cases, 20,480 dependency
edits and contract controls including same-result substitutions, stale
reads, co-edited references and unauthorized effects. First synthetic
routing pilot 57/72 correct, including 10 abstentions. Fresh annotated
pilot 20/30 for Boros, 21/30 for cues and 21/30 for the hybrid. Both
Ptah replays reproduced identical output bytes within each experiment.
Review follow-up: incomplete JSON writes and locale-dependent UTF-8
inputs reproduced and corrected. Four experimental output paths share
one atomic no-replace writer. All 11 local optimized Python tests
passed with exact native Ptah, including concurrent writers; all five
archived prediction, lock and adjudication files replayed byte-for-byte.
No frozen router source, model checkpoint or receipt changed. Fresh
hosted checks and independent review remain required.
Source authentication and operand extraction remain open. Require exact
revision CI and review. Next test should separate ambiguous posterior
and expectation pairs and require complete premises before routing.

## 2026-12-24 · LANG-20 / PTAH-32 · review candidate

Aya owns the experiment. The project owner reviews acceptance. Based on
LANG-19 PR #4 at a11e0c7. [Methods and scoped results](lang20/README.md).
Local CPU tests passed. Six primary arms each matched 192 initial decisions
and 288 extra boundary cases. Two independent LANG submissions crossed
backends without changing outcomes. Additional unused-operation probes
exposed missing overflow and divide-by-zero checks. Fixed lowering and
added regressions. No promotion or runtime changes outside this experiment.
Review follow-up: reproduced wrong concurrent snapshots, negative indices
and output collisions. Use independent call snapshots, explicit packet
validation, bounded worker reads and the shared immutable JSON writer.
Rebind resident programs to the exact reviewed source. All 28 LANG19/20
test methods and eight routes plus resident smoke passed. Original 4,608
timed decisions, 1,536 audit records, 576 resident records and 2,304
stress receipts matched; timing excluded and historical timings unchanged.
Independent follow-up also found generated-worker malformed frames, delayed
surplus output, separate hash/parse reads and weak receipt types. All four
addressed with targeted regressions and the historical replay repeated.
Fresh exact-head CI and review required.
Review the exact revision and stacked base before integration. Next measure
persistent contract costs without weakening evidence freshness.

## LANG-21 / PTAH-33 · 2026-12-24 · review candidate

Aya implements for project owner review. Based on #5 at 6c216b8.
[Results, counterexamples and limits](lang21/README.md). All 28 real
revision pairs matched full replay within the resolved graph and the
four cross-process regression tests passed locally. The extractor left
231 quoted and 15,986 angle includes unresolved. Require CI and review
of the stacked base and companion branches. Next test compiler depfiles
and changes in generated build inputs before any integration.

## Coordinated recovery follow-up
Retain the original 28-pair experiment and pinned revisions as historical
evidence. Recovered the existing local formula-binding and stream-framing
patches from their verified patch files, and independently repaired capture:
lone CR/CRLF include scan with raw digest unchanged, repository-aware
SHA-1/SHA-256 full commit validation, exact blob framing, forward witness
memoization and shared immutable publication. All 13 separate-process
tests and positive/negative typed equation replay passed. The same 28
sealed pairs produced identical 4,738 file decisions, 843 changes, 767
indirect misses, and identical coverage, receipt frames and tokens.
Only timing differed. New CI pins reviewed Ptah 57f5842, SDK main d548e16
and Harness main 8393de3. Existing independent Work archive not transferred;
these are independently tested recovery changes, not its original patch.

## LANG-22 / PTAH-34 · review candidate

Aya for maintainer review. Stacked on LANG #6 at 6bf6c16 and pinned
to Ptah #20 at f479667. Recovered snapshots matched full verification
on 24 new revision pairs. SDK replay increased local input by 3.64%.
[Commands, measurements and limitations](lang22/README.md). Check the
full stack and hosted runs before integration. Next test generated inputs
and independent rollback protection. No release or service change.

## LANG-22 coordinated recovery
Both prior stacks retained. Exact SDK and Harness main pins carried from
LANG-21, Ptah checkpoint candidate now ba1ccaa. Support full Git SHA formats
and non-UTF8 unrelated paths without broadening the compiler depfile grammar.
Use the trusted host's /usr loader mapping and reject unsupported layouts;
enforce ASCII byte framing before SDK invocation. All 23 LANG-21/22 tests,
native binary fixture and 24 sealed revision pairs passed. The 5,451
decisions, 99 changed projected outputs, 35 conservative rechecks, 318 to
163 scan counts and serialized token totals matched the archived experiment.
Historical timings remain unchanged; fresh exact-head Actions and independent
review required. No production authority or deployment.

LANG-23 for maintainer review on #7 with Ptah #21. Two checked
executables had different contracts. Pinned original intent blocked the
weaker replacement. See lang23/README.md for limits. Next evaluate a
different task family and isolate approval storage before any integration.

LANG-23 recovery follow-up: the original proof-enabled predicate and pinned
binary are unchanged. The unconfined historical wrapper accepts an ignored
partial trailing row; the host now refuses nonmultiples of four bytes before
launch and requires exactly one canonical response per complete row. All 25
LANG-21/22/23 tests and the original pinned 256-row gate experiment passed,
including the 3 altered-spec discrepancies and all 8 blocked negative
controls. This is a host-framing check, not a new Rattle proof of the wrapper.
Fresh exact-head CI and independent review required.
