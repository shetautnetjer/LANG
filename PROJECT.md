# LANG-01 project

Purpose: develop and test CPU-first language and claim-verification experiments for the Aya cognitive architecture. This repository is the source owner for its own language fixtures, proof queries, replay tools and experiments, not the sole owner of the Cognitive SDK or Ptah.

## Navigation
- [README](README.md): environment, setup and scope of checks.
- [CTX-01](CTX-01.md), [CTX-02](CTX-02.md), [CTX-03](CTX-03.md): research design and results.
- [CPU workflow](.github/workflows/cpu.yml): hosted reproducibility checks.
- [Cognitive SDK](https://github.com/shetautnetjer/cognitive-sdk): separate implementation owner; its Ptah interface and bridge are not a complete general-purpose language.
- [STATUS](STATUS.md) and [DECISIONS](DECISIONS.md): continuation and decision records.

Acceptance for CPU changes: reproduce the existing CPU suite on the exact proposed revision, retain evidence for failures, and review relevant tests and scope before merging. The structural document check is only a presence check. A green CPU suite is not proof of arbitrary native code, native Alien compilation, formal Rattle verification, CUDA, or downstream learning efficacy.

Repository owner: Shetaut Netjer; task owners are assigned in the corresponding issue or pull request.
