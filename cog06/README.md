# COG-06 · Which improvements should survive a change?

**Use the profiler first. Preserve counterexamples and reopen decisions when dependencies change.** Keep Boros advisory. One agent per arm cannot establish a ranking. The follow-up separates learning from enforcement.

## Blind pilot

Six fresh Codex sessions read one packet each on a shared host. All saw identical visible calls in the same order, with different support. The sessions submitted 36 actions each before hidden scoring. Separation was by instruction and separate contexts. No per-agent sandbox or assurance of unseen pretraining data. Only the sixth packet carried Boros recommendations. No live feedback in this part.

Real Python project code, synthetic cache wrappers and generated call sequences. Each target project contributed 12 challenges and was absent from fitting and retrieval history. No upstream patches or general repo repair claim. The seed harness gives uncached input/output pairs. The evolved harness also counts hits and conflicting outputs. The diagnoses summarize earlier failure modes. History adds 36 earlier attempts with outcomes from the 180 training examples. LANG adds a bounded pair check. Guided retrieval uses predicted action then transform and profile similarity to retrieve one example per task. These are concrete experimental implementations of the six approaches. The different text budgets and agent variation confound attribution.

| Agent support | Optimal /36 | Unsafe batches | Repeated unsafe within project | Valid calls saved /44 |
|---|---:|---:|---:|---:|
| No history | 33 | 1 | 0 | 42 |
| Profiler alone | 35 | 0 | 0 | 44 |
| Plus diagnoses | 31 | 3 | 1 | 40 |
| Plus edit history | 31 | 3 | 1 | 40 |
| Plus LANG checks | 31 | 3 | 1 | 40 |
| Boros retrieval and LANG | 33 | 1 | 0 | 42 |
| Boros alone | 29 | 2 | 1 | 38 |
| Best visible action rule | 31 | 3 | 1 | 40 |
| Always use exact inputs | 13 | 0 | 0 | 36 |

K keeps a transformed key. O reopens by falling back to exact inputs. T retires the cache. These are fixed remedies, not generated patches. See [protocol](PLAN.md), [submissions](decisions.txt), [blind results](results.json), [history](history.json). Each unsafe batch produced one wrong output in this pilot. Miss 30 for the profiler cost no calls because exact caching and retirement tied. In case 31, length appeared safe for ASCII strings, but Test and T猫st have equal string lengths and different terminal widths. LANG cannot anticipate an unobserved input. Scores are simulated calls avoided excluding any batch with a wrong result. No claims about latency, tokens, monetary savings or net speed.

## Exploratory sequential test

After inspecting the pilot we ran 360 generated batches with new seeds on the same three projects and templates. Inputs can recur. These are automated policies without new LLM calls. Each policy decides before seeing later outputs. A refit uses the original 180 samples plus completed batches every 90 decisions. Every batch is evaluated against uncached execution, including for unchosen alternatives. This rich feedback would have a cost in production.

| Policy | Optimal /360 | Unsafe | Repeats | Valid hits |
|---|---:|---:|---:|---:|
| Visible rule | 283 | 34 | 30 | 367 |
| Frozen Boros | 255 | 15 | 14 | 352 |
| Frozen with visible LANG veto | 255 | 15 | 14 | 352 |
| Periodic refit | 279 | 17 | 15 | 375 |
| Rule with memory veto | 304 | 4 | 0 | 393 |
| Frozen with memory veto | 266 | 1 | 0 | 364 |
| Refit with memory veto | 291 | 1 | 0 | 389 |

Here a repeat is another unsafe keep for the same project and transform. The memory veto blocks a keep after a visible LANG conflict or a previous confirmed wrong batch for that pair. It selects exact caching if exact repeats exist in the probe, otherwise retirement. **Zero repeats follows from this rule by construction.** Refit alone increased optimal actions and also increased unsafe choices. The simplest memory rule saved four more calls than guided refitting but made three more unsafe choices. Zero incorrect results is still unmet. See [follow-up](follow.json).

LANG checks the finite set of observed key and output pairs for disagreement after any one insertion. The Python generator supplies the equality relationships. Independent grouping and actual cache replay cross-check the verdict. This does not prove general correctness. The model is a Boros 9–12–3 portable CPU network with one-hot targets. Python replay checks identical parameters. No native Rattle attestation, C++ SDK integration, GPU or deployment.

## Actual dependency change

[pyhumps 3.5.0](https://github.com/nficano/humps/blob/v3.5.0/humps/main.py) and 3.8.0 were executed on two extra probes. With decamelize, None and the string "None" formerly both returned "none". In 3.8.0 the first returns an empty string, so a stringified cache key must reopen. Conversely, stripping surrounding whitespace became valid on the tested pair. Version changes can invalidate an old veto too. Future trials should bind witnesses to the exact dependency and replay them before extending a veto.

## Replay

Python 3.12.16 on Linux, g++, OpenSSL development headers. Use Click 8.4.2, packaging 26.4, more-itertools 11.2.1, pyhumps 3.8.0, webcolors 24.8.0 and wcwidth 0.9.5. Set PYTHONPATH to an absolute [Boros checkout](https://github.com/RattleSolana/boros/tree/09a130a8bb7bd44781cc690d7bc270a6489f7969). The cloud run fetched its portable modules and dependencies with empty package initializers. Set HUMPS35 to the downloaded v3.5.0 humps/main.py above. Its SHA-256 is checked before loading. Run bash check.sh here. This rebuilds LANG and compares all generated packets, checkpoint bytes, history and both reports with stored files. Recorded submissions are replayed, not regenerated.

Next test the same conditions with several sessions per arm, new repositories and multiple real revisions. Charge verification and agent calls. Measure how often reopening a stale veto restores a useful optimization without accepting a wrong result.
