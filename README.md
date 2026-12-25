# Aya cloud CPU workspace · LANG
On Linux x86-64 with glibc, Bash, g++ 14, Python 3 with venv, curl, GNU tar and zstd, run

    bash setup.sh
    bash check.sh

Use setup.sh as the environment setup command in a fresh cloud checkout.
Allow GitHub release downloads and PyPI for setup. Checks run offline.
An optional AYA_CACHE directory can contain lean.zst and the pinned Z3 wheel.
Allow 4 GB free. Local environments and generated files are excluded from the archive.

## Cloud checkpoint · LANG-01
Owner Aya, review Khamani. CPU only. No secrets or GPU required.
Use bash setup.sh as the Codex setup command. For offline Alien testing, also run
bash check.sh && bash alien.sh during setup to populate the source cache.
Re-run bash check.sh && bash alien.sh after changes.

GitHub Actions verifies main and pull requests and supports manual dispatch.
[Cloud run with Alien](https://github.com/shetautnetjer/LANG/actions/runs/50899723035)
passed C++ replay, UBSan boundary checks, Z3, Lean, and Alien stage-zero execution.
The local Alien VM matched 128 cases. The mutant disagreed on 124.
This tests interpreted expressions. Native Alien compilation is unconfirmed.
Lean checks an integer identity, not the compiler or runtime binary.
The earlier verification.txt is the original CPU run.

### Rattle · blocked
The upstream checkout had no built compiler. The current cloud worker has about 10 GiB.
The opt-in script bash rattle.sh --bootstrap targets an isolated x86-64 AVX2 Linux host
with 32 GiB RAM, Bash 4.4+, Rustup, Cargo, GCC, Git, curl and Bazelisk as bazel.
Allow 4–6 hours plus space for build products. Only the missing-compiler path has been tested.
Next, run the ten branch assertions on a suitable CPU host. The smoke build removes
the total annotation and uses upstream's unproved Rust dialect for execution only.
Keep formal Rattle verification outstanding. No CUDA tests requested.

## Checked CPU inputs
LANG-01/checked.hpp provides aya::Bin::make(p,n) for signed 64-bit counts.
Invalid or oversized pairs yield an empty optional. Validate once, reuse the immutable
bin, then call loss(bool) for the actual error count. The internal loss2 primitive
returns double that value and still relies on caller preconditions.
The CPU boundary is opt-in. The proof covers the mathematical expression only.
The native wrapper is exercised by boundary tests, not formally verified.
The build checks Z3 on every intermediate, including dead expressions.
Sixteen doublings of p fit the domain. Seventeen can overflow even if the return
value is unchanged. Solver results must be conclusive before using the kernel.

Reference forks: https://github.com/shetautnetjer/alien and https://github.com/shetautnetjer/rattle.
Keep pinned upstream revisions for repeatable comparisons. No source copied from the forks here.

## DIFF-01 and CTX-01
After bash check.sh, compare two .aya files with python3 diff01.py OLD NEW,
or two Git snapshots with python3 diff01.py BASE HEAD --git-path LANG-01/replay.aya.
Both revisions are compiled with the same current executable. No code from Git
is executed. JSON includes source and compiler identities, edited lines, changed
and retired proof queries, invalid bindings and a witness when available. The exit
status is zero when the new source passes the fixed Z3 contract. Integer output
equivalence is separate from representability. A compile error leaves equivalence
unknown. This does not compare arbitrary C++ commits or certify generated binaries.
Recompute after changing compiler, domain or inputs. See [CTX-01](CTX-01.md).

[CTX-02](CTX-02.md) compares optional context retrieval and revision of scoped knowledge across a simulated backend migration.

[CTX-03 and CRYSTAL-01 through 05](CTX-03.md) cover scoped claims, compression, amendment replay and adaptive retrieval.

## License

The original work in this repository is available under the [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE). Section 2 excludes Anthropic and the other parties defined there. Copies and derivatives must preserve the applicable notices and restrictions. See the license for the independent-user provision and full terms.

Third-party materials retain their original terms. This license does not cover external works linked from this repository.

## LANG-18 / PTAH-30

[Optional Mathlib, Z3, Rattle and Ptah verification](lang18/README.md) for the bounded loss language.

[LANG-19 / PTAH-31](lang19/README.md) adds experimental typed equation calls, dependency checks and native Ptah replay.

[LANG-20 / PTAH-32](lang20/README.md) compares six math and coding paths and tests optional compilation to Ptah.

[LANG-21 / PTAH-33](lang21/README.md) compares incremental verification and receipt transport across real Git revisions.

### LANG-22 / PTAH-34

[Compiler inputs, restart recovery and end-to-end verification](lang22/README.md)
covers the C++ replay prototype, held-out results and binary example.

[LANG-23 goal preservation and Rattle gate](lang23/README.md)
