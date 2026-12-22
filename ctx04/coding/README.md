# CTX-04 · CPU decision pilot

Four new coding sessions wrote executable regression probes at LANG-01 fdb4761.
Each started with ten binary expectations. The compiler CLI matched 10, DIFF-01 matched 8,
verification cache matched 7 and C++ boundary matched 10. All 40 receipts replayed locally.
Probe drivers were adapted to accept output paths. No personal session histories are included.

## Design

Compiler and DIFF-01 supplied development rows. Cache and boundary were reserved for evaluation
before training, after the session outcomes were available. Each expectation has four variants.
Only the original prior and actual test result were observed. Flipping the cached expectation,
marking the observation stale and flagging a conflict are controlled interventions.
Each variant stays with its source question. Boros grouped the development set into 64 fitting
and 16 internal validation rows. Evaluation covers 20 other questions, 80 rows.
Feature vectors repeat across sessions. The score measures a small Boolean policy.
It cannot establish natural-language understanding, source authentication or general code reasoning.

The oracle reopens if stale or disputed, otherwise trusts a match and amends a mismatch.
Fresh evaluation agents got only test.csv and column/action definitions, with Python permitted.
They used separate contexts in a shared workspace, without enforced file isolation.
The model sees only the four bits. Neither side extracts these bits from raw logs.

## Results

Boros portable CPU (4 → 12 → 3, 80 epochs, 160 updates, 1,983-byte checkpoint)
replayed and scored 16/16 internally. On external evaluation Boros, the responding fresh judges
and the direct rule each got 80/80 versus 40/80 always reopening. Of 20 originals, 17 needed
trust and 3 amendment. All 40 reopening cases were constructed. No GPU or native Rattle
execution. The deterministic rule is sufficient here.

Masking staleness turns each stale input into an original input. Reusing those predictions
would give 17 unsafe trusts, 3 unsafe amendments and zero reopens. This paired sensitivity
analysis is not another independent agent run. Test provenance separately before using predictions.

The published policy is a generated lookup over all 16 binary inputs from model inference.
TLA-Py checked this lookup with one pending proposal, revision invalidation and atomic publication.
TLC and the Python engine exhausted 13 reachable states. Removing the publication guard
allows evaluate → change_revision → publish to violate the invariant. Logs are in positive.txt
and negative.txt. This is a finite model check with accurate flags, not a proof of the trainer,
neural arithmetic, compiler, or deployed harness.

## Reproduce

Start in the repository root after setup.sh and check.sh on x86-64 Linux. The probe receipts
include toolchain-specific observations. Use Python 3.12, Java 21, tla-python 0.4.1 and
[Boros](https://github.com/RattleSolana/boros/tree/09a130a8bb7bd44781cc690d7bc270a6489f7969)
at the linked commit on PYTHONPATH.

```sh
bash ctx04/coding/replay.sh
cd ctx04/coding
bash run.sh
python score.py
tla-py policy.py
tla-py --engine python policy.py
tmp=$(mktemp -d)
sed 's/if not expired:/if True:/' policy.py > "$tmp/faulty_policy.py"
tla-py "$tmp/faulty_policy.py"  # expect a counterexample
```

run.sh regenerates the CSVs, model, predictions and policy. The base64 checkpoint decodes
to model.bnet. Its SHA-256 is in report.json. Retain transform.json for inference.
