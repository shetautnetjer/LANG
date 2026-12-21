# CTX-01 · Can a fresh agent repair LANG-01 from a smaller packet?
Five fresh agents without inherited chat history, one per arm. Each read one fixed packet in
a separate session and returned JSON for nine edits, with no follow-up. Agents shared a
filesystem and were instructed to read only their own packet. This was protocol isolation,
not a sandbox per arm. All were given the same problem statement and one-line repair rule.

| Evidence | Packet tokens | Saved vs full | Fixed | Valid edits preserved |
|---|---:|---:|---:|---:|
| All tracked files plus candidates | 16530 | — | 6/6 | 3/3 |
| Unified Git-style diffs | 1087 | 93.42% | 6/6 | 3/3 |
| Graphify top three source files plus candidates | 3249 | 80.34% | 6/6 | 3/3 |
| Original plus DIFF-01 summaries | 1154 | 93.02% | 6/6 | 3/3 |
| Summaries plus prior lessons | 1212 | 92.67% | 6/6 | 3/3 |

Packet tokens include the shared task. Counts use tiktoken 0.14.0 o200k_base
and exclude system prompts, tool framing, generation and retrieval costs. They are
not provider billing or total session usage. Full includes historical evidence logs.
DIFF-01 took 1.98 seconds to produce the nine reports once on this CPU worker.
Graphify ranked files for "loss2 p n integer bounds compiler replay signed_count"
at 4be25d8. We used the first three paths with current contents at b8380b4.
The test inputs are synthetic revisions. The diff arm used Python unified_diff with
three context lines. The combined arm adds a fixed IV-01 lesson including overflow
thresholds, not a live memory service. The full repository already contains earlier
lessons. The summaries expose Z3 outcomes, so this measures assisted end-to-end
repair, not independent detection skill.

## Evidence and replay
Run bash setup.sh and bash check.sh. Then python3 ctx01/grade.py replays the
recorded answers. It requires a KEEP for safe edits, checks every distinct proposed
program with full Z3 and Lean, and exercises accepted code under UBSan with replay,
bounds and a separate 100000-pair native test. The extra native test was added after
answers arrived. No agents saw the grader. CI replays answers without calling a model.

To reconstruct the packets with a checkout containing the experiment base:

    python3 ctx01/pack.py b8380b4bb31f09acf1725c59b7a134a61519f2e1 /tmp/packets

Use the experiment compiler and original replay.aya. ctx01/packets.json lists
original hashes and counts. ctx01/answers.json contains exact responses by arm.
Do not expose answers or this report in future holdouts.

## Interpretation
No observed regressions in 15 preserve decisions. These are repeated cases,
not independent samples. Example D cancels a sign reversal by changing subtraction
to addition. C has equivalent mathematical output but an unsafe dead expression.
The plain diff was smallest. Start with a diff for local edits and escalate to
solver evidence for ambiguous cases. Test that policy on unseen multi-file changes
with randomized repeated agents before claiming general accuracy or speed gains.
