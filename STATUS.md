# Current checkpoint

## 2026-12-23 — LANG-01 clean-merge setup

State: CI and project-record proposal pending exact-head hosted verification and repository review.

Baseline: [2afdb17](https://github.com/shetautnetjer/LANG-01/commit/2afdb1796b5337549f5e777221dce271e075402c).
The [baseline CPU Actions run](https://github.com/shetautnetjer/LANG-01/actions/runs/51200090319) succeeded, including setup/check, Alien stage-zero, benchmark and CTX-01/02/03 steps. Existing README records a prior [Alien run](https://github.com/shetautnetjer/LANG-01/actions/runs/50899723035) with 128 matched cases and 124 mutant disagreements; these are archived observations, not a new run.

Scope: preserve the existing tests, label aggregate acceptance explicitly, check required project records, and support development and review branch CI. Historical experiments remain on their original branches.

Blockers and limits: native Alien compilation is unconfirmed; formal Rattle verification is outstanding; the optional Rattle smoke path was previously tested only with a missing compiler. No CUDA validation is in scope. Lean verifies the stated mathematical identity, not the compiler/runtime binary.

Next action: verify the proposed exact-head jobs, review and merge the change through the authorized repository process, then confirm edge and required checks are configured separately. Do not claim protection or successful promotion from the existence of this file.
