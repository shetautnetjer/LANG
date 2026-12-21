# Aya cloud CPU workspace · LANG-01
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
[Cloud run with Alien](https://github.com/shetautnetjer/LANG-01/actions/runs/50899723035)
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
