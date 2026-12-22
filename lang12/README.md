# LANG-12 · New tests for paths missing from a baseline

Use measured coverage wherever the code exposes it. Preserve a single agent's useful test even if other agents omitted the path. Treat Boros as an investigation ranking signal until it beats direct measurements.

## What ran

Three fresh Codex agents took concurrent jobs on the [ADE-03 board](../ade03/README.md). They could inspect the source and the smoke-test description. They received no candidate input list. Each chose up to 12 new inputs and predicted outputs. The verifier separately enumerated 480 legal combinations of four pure functions, integers 1–15 and three binary choices each. It validated proposals against the clean implementation and changed one return site at a time to a wrong result. The 20 reachable return sites have unique output labels within each function. This is white-box test discovery on a bounded synthetic fixture. It does not measure general bug discovery or prove the reference implementation is correct.

| Suite | Total executed tests | Seeded return faults detected |
|---|---:|---:|
| Smoke | 12 | 7/20 |
| One parameter varied at a time | 48 | 14/20 |
| Smoke plus any one worker | 24 | 19/20 |
| Smoke plus paths proposed by a majority | 24 | 19/20 |
| Smoke plus verified union | 25 | 20/20 |
| One-factor plus coverage-guided additions | 54 | 20/20 |

Amber alone proposed restore.rebuild. Jade and Indigo supplied schedule.park. Deduplication by observed outcome works only because each label maps to exactly one site here. Real implementations need instrumented branch identifiers and assertions on behavior. The small union was selected after validating all proposals. It is a replay suite, not a measure of total discovery cost.

## What Boros learned

router.py trains a new portable CPU regressor on 180 generated functions with 794 reachable site examples. Groups split by function into 633 fitting and 161 validation rows. Its ten syntax features describe conditions and preceding branches. Labels come from executing the one-factor policy on the generated training functions. No agent test inputs, held-out outputs or reference coverage are model features. Scores are unconstrained regression values, not calibrated probabilities. Internal RMSE was 0.3845 versus 0.4901 for the training mean.

At the fixed 0.5 cutoff Boros flagged five of six real gaps in the evaluation fixture. It missed quote.freight and requested quote.ferry unnecessarily. With six additions the result was 19/20. Selecting six via measured coverage caught 20/20. Ranking by score reached 20/20 after eight proposals, compared with ten in the recorded agent order. This is retrospective selection from the available pool. It saved no agent calls in this run. The model did not author the tests.

The [six additional tests](new_tests.json) are individually necessary relative to the one-factor suite under the seeded fault model. replay_tests.py removes each in turn and checks the count drops to 19. The 25-test union used about 5.7 microseconds of local CPU per replay, versus 8.2 for one-factor and 93.5 for exhaustive replay. Medians of 30 batches of 300 iterations, excluding startup, mutation generation, ranking, worker calls and training. No token or dollar comparison is available.

## Reproduce

Use Python 3.12 with the RattleSolana/boros checkout 09a130a8bb7bd44781cc690d7bc270a6489f7969 on PYTHONPATH. From this folder run bash check.sh in a disposable checkout. paths.py refreshes new_tests.json and router.py regenerates the model. run outputs include timings that vary by host.

## Research note · Stanford CS25 and verifiable exploration

Denny Zhou's [April 29, 2025 Stanford lecture](https://www.youtube.com/watch?v=ebnX5Ur1hBk) and [slides](https://dennyzhou.github.io/LLM-Reasoning-Stanford-CS-25.pdf) distinguish decoding, prompting and training. The slides emphasize intermediate computation, reliable verification for reinforcement learning and aggregation over alternative solutions.

- [Wang and Zhou, Chain-of-Thought Reasoning Without Prompting](https://arxiv.org/abs/2402.10200) found that alternative decoding paths can surface reasoning in pretrained models and that it correlated with higher final-answer confidence in their experiments. Confidence alone does not certify correctness. This does not establish what any later proprietary model learned during training.
- [Wang et al., Self-Consistency](https://research.google/pubs/self-consistency-improves-chain-of-thought-reasoning-in-language-models/) aggregate answers to the same question across sampled solutions. Our agents proposed sets of tests. Set coverage and answer voting are different objectives. This experiment is not a replication of self-consistency.
- [Chu et al., SFT Memorizes, RL Generalizes](https://arxiv.org/abs/2501.17161) study specific rule and visual variants. Those comparisons do not imply universal failure of supervised training. This run uses supervised regression, not reinforcement learning.

Next experiment: pre-register the scoring rule, hold out whole repositories and pay for extra proposals only where independent coverage evidence is inconclusive. Include mutations invisible to return labels, such as side effects and exceptions, before using a coverage reward for learning.
