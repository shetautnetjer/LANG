# LANG-17 · Discovering what a claim depends on

Three fresh Codex workers saw inputs and outputs for three small CPU simulators. Each could run 36 interventions. Each submitted 12 baseline values and their own dependency lists. No edges or change list were supplied. The initial protocol is in [plan.md](plan.md). After seeing perfect discovery, we repeated the experiment with three different fresh agents on the same systems with names replaced and field positions shuffled. Instructions separated workers in a shared filesystem. This is a synthetic pilot with meaningful field names in the first round. The second round also changed workers and probe choices, so it cannot isolate the effect of naming.

### Discovery

Each named worker found all 57 possible links with no false positives against a separately enumerated source-level map. The masked workers found 52, 38 and 35 with 2, 2 and 0 false links. Their union found 57 with four false links. A vote of at least two found 39 with none false. Seeing a change after a single-input intervention identified only 33 links with names and 27 without. Agents inferred other dependencies including conditional paths. IDs, outputs and exact probes are retained in each worker's JSON and log files.

### Which crystals should reopen?

We varied one input across 0–12, deleted one field or set pairs to extremes, always starting from baseline. After removing duplicates, 501 system edits generated 2,004 claim decisions per round. Of these, 724 changed value or required a missing input. Reopening is counted once per claim. A missing value means unresolved. Guarded means the union of Boros recommendations and recorded reads. Counts are replay workload, excluding instrumentation, training, discovery and CPU cost.

| Method | Named checks | Missed | Masked checks | Missed |
|---|---:|---:|---:|---:|
| Full replay | 2004 | 0 | 2004 | 0 |
| Single-field empirical effects | 1011 | 22 | 851 | 88 |
| Majority | 1545 | 0 | 1167 | 59 |
| Any worker | 1545 | 0 | 1629 | 0 |
| Baseline reads | 1341 | 0 | 1341 | 0 |
| Boros | 1035 | 8 | 985 | 58 |
| Guarded | 1351 | 0 | 1344 | 0 |

Boros used the portable regression engine. Each fit excluded the whole evaluation system, with positive rows repeated four times and cutoff 0.5. Ten features cover agent support, observed effects, baseline reads, edit size, deletion, magnitude, direction, a zero replacement and the prior claim value. No post-edit values are features. Workers still probed the held system. On edits absent from every worker's probe log Boros missed 8 of 650 required reopenings with names and 58 of 661 without. All eight named misses involved two simultaneous changes, including expiration and a trust change. An exploratory retrain without the read feature missed 8 and 64 respectively. No system-independent reliability claim is warranted.

Use observed reads for these deterministic tasks. Keep unconfirmed edges for investigation where tracing is incomplete. Recompute reads after each relevant change. See [ADE-08](../ade08/README.md) for the sequential counterexample. The baseline read set is available from a separately instrumented per-output evaluator, not from agents. All nondeletion outcomes were checked against the simulator. Deletion semantics and read sets use the same evaluator.

### Replay

From lang17 use Python 3.12, RattleSolana/boros 09a130a8bb7bd44781cc690d7bc270a6489f7969 on PYTHONPATH and a built LANG-04 verifier. Run bash check.sh. To run the exploratory python ablate.py also decode the LANG-14 traces per its README. Inspect recorded decision rows with base64 -d decisions.jsonl.gz.b64 | gzip -dc and repeat under masked/. Rows include features in study17.py order, pre-threshold score, edit, expected result and whether workers tried it. The first round reproduced byte-identical results and rows on this host.
