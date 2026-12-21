# Aya cloud CPU workspace · LANG-01
On Linux x86-64 with glibc, Bash, g++ 14, Python 3 with venv, curl, GNU tar and zstd, run

    bash setup.sh
    bash check.sh

Use setup.sh as the environment setup command in a fresh cloud checkout.
Allow GitHub release downloads and PyPI for setup. Checks run offline.
An optional AYA_CACHE directory can contain lean.zst and the pinned Z3 wheel.
Allow 4 GB free. Local environments and generated files are excluded from the archive.
The manual GitHub Actions workflow is optional and has not been deployed.
No account, PC connection, model key, running service or GPU is needed for the CPU tests.

## Continuity checkpoint · 2026-12-21
Owner Aya. Review Khamani. Objective: reproducible CPU development while the workstation is offline.
See verification.txt for the cloud run. The solver checks the fixed expression and signed intermediate bounds.
Lean checks the generated mathematical identity and rejects a wrong variant.
Neither checker establishes binary or compiler correctness. The tests use synthetic data only.
Throughput varies by host. For the original experiment see LANG-01/README.md.
The upstream Alien release lookup returned no release and Git transport failed certificate verification.
Alien and Rattle remain unvalidated. Next compare independent outputs against identical CPU fixtures.
CUDA is deferred until a GPU is available. No repository changes upstream.
