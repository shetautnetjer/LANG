# What transfers from NeuralSplice?

**Choose a proposal using evidence already available. Let an independent verifier decide whether its output can be used.** In a software workflow, successful speculation means reaching a verified goal sooner after paying for wasted work. The number of suggestions accepted is only a diagnostic.

## Source review

We read the [v1.0.0 technical paper source](https://github.com/joshuaswarren/neuralsplice/blob/v1.0.0/paper/neuralsplice.tex) (Git blob 2b07539b3d7da81a8a4b57919844b35c32e06f6c), specifically the policy, protocol, scope and proof coverage sections. Also see the [engineering article](https://joshuawarren.com/blog/neuralsplice-1-0-deep-dive/), [published benchmarks](https://github.com/joshuaswarren/neuralsplice/blob/main/docs/BENCHMARKS.md) and [separate retest](https://gist.github.com/wjarka/2b59912554fb0513dc6a6a2a01677413).

- Neural Reflex uses prior observations to select speculative depth. The paper describes discounting old reward and count by 0.9 and updating the chosen arm using emitted tokens per elapsed time. Our controller instead sees both measured alternatives during offline training. It predicts the advantage of one speculative repair. These experiments do not reproduce the bandit or a token decoder.
- A stale asynchronous advisory result can fall back to the local policy. In [protocol.aya](protocol.aya), an expired ticket cannot authorize a commit. A changed revision voids the old result. The actual experiment operates on immutable inputs per trial. Only the protocol test simulates a mid-flight revision change.
- Transactional rollback is useful because a proposer can be wrong. Our equivalent is a disposable repair under a fixed objective. Original observations always run. Illegal proposals raise errors. A successful draft never changes the main workflow until the original has failed and both verification conditions hold.
- The project's proof map qualifies its coverage. Greedy token acceptance and a bounded protocol do not establish correctness of arbitrary generated software. The analogous distinction here is safety of a finite workflow versus equivalence of all allowed release states. Each needs its own check.
- A warm prefix can eliminate prompt processing while still losing to another already warm engine. In the earlier RTX 3090 table the reported 83.3× compared a forced new request with a warm same-worker prefix. The separate 938bec5b report has a cached 245,760-token code median of 2.8470 seconds plain versus 3.0680 managed. Different revisions and settings prevent attributing the change to one feature. That is why we use competitive deterministic and wait baselines and keep repeats separate.

## Implication for Aya

Use the prerequisite graph to identify conditions that can already be settled. Forecast costs only for remaining uncertain choices. A model can predict workload conditions but should never provide its own acceptance certificate. The first ten-feature model missed transitive context. A second model received exact prerequisite coverage and processor eligibility. On two eligible logical CPUs, its timing was close to an inexpensive fixed rule. This is not evidence for a general learned scheduler.

## Deferred until the PC returns

No GPU, CUDA, Apple Neural Engine, inference server or NeuralSplice binary was used. A later experiment can pin model, tokenizer, quantization, context, sampling and software revisions. Alternate plain warm reuse and accelerated warm reuse, with a separate cold measurement. Test unchanged prefixes, changed prefixes and failed speculative paths. Record verified goal completion, first-token and end-to-end times, total CPU and GPU work, memory pressure, rollback behavior and exact greedy token parity. Treat cross-engine transfers as a separate arm and charge the prefill host and network. No future job has been scheduled.
