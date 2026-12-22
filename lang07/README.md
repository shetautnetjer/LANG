# LANG-07 · When is verification worth its cost?

Use exact SQL lookup for known terms and explicit edges for known older IDs. Neural similarity suggests candidates when neither key is available. Mandatory consistency checks stay outside the learned routing policy. CPU-only prototype, synthetic examples.

## Evidence and agents

Eight claims use an explicit global build revision. Source objects are checked against a complete pinned manifest before considering the current revision. audit.py asks Z3 whether current assertions are consistent, then whether a counterexample to the proposed value is satisfiable. An inconsistent set must reopen before testing entailment. No present data means unknown. A valid object hash alone cannot establish truth. The trusted checkpoint in bridge.py is reconstructed from fixture definitions. A deployed system needs a separately trusted issuer and revision scope.

| Claim | Evidence | Decision |
|---|---|---|
| A | Superseded value | Amend 32 to 64 |
| B | Conflicting issuers on the same revision | Reopen |
| C | Missing object | Reopen |
| D | Modified object | Reopen |
| E | Independent agreement | Accept |
| F | Only an earlier revision | Reopen |
| G | One current and one stale value | Accept current |
| H | Current source disagrees | Amend 30 to 25 |

Four fresh contexts inherited the same incorrect three-vote rule. Two saw only the cache and both reopened everything (4/8 exact decisions each, zero unsafe approvals). A third could inspect evidence but lacked a definition of current. It accepted F and reopened G, scoring 6/8. The fourth received the global revision definition and got 8/8. Single small packet and different instructions. These agents did not independently originate the misconception. More trials are needed.

## Safety math

policy.aya checks verify, merge, edit, delete and dispute transitions. A live claim must be checked at its current revision with agreement. The native finite checker reached nine states. smt.cpp reads the same native C++ AST and emits SMT-LIB initiation and one-step preservation obligations for Z3 over mathematical integers. UNSAT means there is no violation of those obligations. SAT may be an unreachable induction witness in general. Native search independently reached failures on all four injected bugs. Safety.lean separately proves the analogous abstract transition rule with arbitrary natural revisions. It also checks an arithmetic identity for the cost threshold. No proof of compiler equivalence or real-world truth.

bridge.py instantiates a publication reachability query for each evidence decision. Only E and G could publish. Dropping a conflicting source, rolling back revision and replaying a different key were rejected. The model abstracts merge as publication and delete as logical invalidation. It does not physically erase data. A successful verification event is assumed trustworthy. Boros cannot set it.

## Retrieval

16 synthetic topics across three versions. Current-only document search uses 16 labels. One literal and one handcrafted paraphrase per topic, plus the same paraphrase with an old ID. Graph traversal starts only with an ID. Hybrid follows that link first, otherwise exact SQL then MiniLM. SQL baseline tries exact match then SQLite FTS5. Queries deliberately have little lexical overlap. Neural retrieval uses quantized ONNX MiniLM, masked mean pooling, normalized cosine, one CPU thread. Reported times are warm medians excluding index and model loading.

| Top one | Literal | Paraphrase | Paraphrase with old ID |
|---|---:|---:|---:|
| SQL | 16 | 0 | 0 |
| Graph | no anchor | no anchor | 16 |
| Neural | 16 | 10 | 10 |
| Hybrid | 16 | 10 | 16 |

Hybrid first choice was correct 42/48. Neural top three covered 14/16 paraphrases. SQL exact lookup took 3.74 microseconds, graph 5.38 microseconds on linked queries, neural paraphrase 1.48 ms. No production-scale speed claim.

## Optional audit cost

Boros portable CPU regression learns a clipped error score from age, edit count and shared origin. Synthetic group split 1,632 fitting rows and 416 internal holdout. External seeds 702–721 give 20 batches of 1,024. Verify when estimated probability times damage exceeds audit fee. Simulation assumes an audit catches every error, assigns invented cost units, excludes inference overhead and does not model deployment. Fees and losses are separate in value.json.

| Strategy | Checks | Misses | Cost |
|---|---:|---:|---:|
| Always | 20480 | 0 | 76804 |
| Never | 0 | 6376 | 142335 |
| Constant training prevalence plus cost rule | 14115 | 1997 | 57886 |
| Boros | 13312 | 1799 | 53913 |
| Known generating probability | 12840 | 1894 | 53530 |

Boros reduced total cost 29.8% versus always and 6.9% versus the constant-risk baseline, beating the latter on 20/20 batches. Its missed errors cost more in aggregate than the baseline's misses. Keep this experimental policy for low-stakes optional work only.

## Replay

From this directory run bash check.sh with C++20, OpenSSL, Python 3.12, z3-solver 5.5.0.0 and Lean 4.8.0. Run python value.py with RattleSolana/boros 09a130a8bb7bd44781cc690d7bc270a6489f7969 on PYTHONPATH to retrain and print costs. Run python retrieve.py with numpy, onnxruntime 1.32.0, tokenizers 0.21.4 and MODEL7 pointing at a folder with Xenova/all-MiniLM-L6-v2 files. Expected SHA256 values follow.

- tokenizer.json da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0
- onnx/model_quantized.onnx saved as model_quantized.onnx afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1

Future CUDA experiment should compare batched embedding and candidate scoring against CPU including transfer costs. Retain CPU verification as a differential reference.
