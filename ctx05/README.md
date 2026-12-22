# CTX-05 · When should an agent recheck a crystal?

Three fresh agents and a CPU model predicted whether cached outputs would reproduce.
The evaluation used 410 target calls with seven real mismatches. No target result or
staleness flag was in the agent view or model features. Rechecking a drift earns five
points and an unnecessary recheck costs one. The maximum budget was 20 checks.
A check means selecting the call for replay. The evaluator had already executed every
call to establish the reference. Costs exclude collecting telemetry and reading patches.

| Selector | Checks | Found / 7 | False alarms | Points |
|---|---:|---:|---:|---:|
| Trust everything | 0 | 0 | 0 | 0 |
| Recheck when sibling output differs | 8 | 6 | 2 | 28 |
| Boros regression above 1/6 | 14 | 6 | 8 | 22 |
| Boros ranked first eight | 8 | 6 | 2 | 28 |
| Fresh A before and after examples | 9 | 6 | 3 | 27 |
| Fresh B and C each, before and after examples | 6 | 6 | 0 | 30 |
| Exploratory Boros with patch tokens above 1/6 | 19 | 6 | 13 | 17 |
| Exploratory full patches, each agent | 7 | 7 | 0 | 35 |

**Finding.** With eight checks, the smaller training run caught four and the larger
six. Training size, release mix, updates and internal holdout also changed. The
larger model tied a simple telemetry rule. Without peer features it found only one
at eight. The eight-check comparison is retrospective, matching the rule's volume.
Giving agents earlier labeled examples did not change their selections. With patches
all three additionally found ID 341. In humanize 4.14.0 naturalsize(NaN) raises
ValueError after an integer exponent conversion replaced a loop. Infinity still
returned the old output. Nearby behavior alone missed the broken assumption.
Use the cheap rule as a baseline and test patch review for uncovered edge cases.

## Sources and blinding

- From [humanize](https://github.com/python-humanize/humanize) tags in versions.txt,
  10 functions × 20 target/peer pairs × 5 transitions gave 1,000 observations.
  The first three transitions supplied 600 development examples. Grouped Boros fitting
  used 480, reserving 120 for validation by function-transition. The last two
  transitions supplied 400 test examples. The same input grid recurs over time.
  Target and peer inputs are distinct. The feature extractor compares sibling returns
  and exception types itself. This is instrumented version replay, not user chat.
- The other ten test cases replay the actual CTX-04 compiler coding session
  against the pre-IV and IV-01 C++ compiler blobs 80c4997cf2a8ead267b5d4c1298736d619d7b804
  and ea5f8bad816b86d86df3fe471c71263be3e2266e. All new receipts matched the recorded session.
  Two claims changed, both about split queries. Peer CLI tests use different source programs.
- Each crystal records a prior output or exception class. Mismatch is a reason to
  investigate, not proof that a new result is correct. Python patches compare
  AST-normalized function bodies without docstrings. CLI patches use Git.
- The evaluator saw outcomes during dataset construction. Agents were instructed
  to read only blind.jsonl, then also learn.jsonl, then also patches.txt. Three independent
  starting contexts, same agents across phases, shared filesystem, no enforced isolation.
  No test feedback between rounds. Agent outputs are recorded in agents.json.
  The first two phases shared target/peer fields and diff sizes. Agents saw names
  and literal strings while Boros saw numeric features. The last phase added source
  hunks for agents and a separate 32-bin signed-line token histogram for Boros.
  This phase was added after seeing the first miss. Only seven positives, clustered
  in three functions. The three judges evaluated the same cases.
- Boros portable Python 9→12→1, 20 epochs, 300 updates. Scores can exceed [0,1].
  The 1/6 utility threshold is a heuristic, not calibrated. The early comparison
  used 160 fit rows from transition one. No native Rattle, GPU or production deployment.

## Reproduce

From ctx05 on Python 3.12 run the following. archive.py restores local files or
checks them against the stored compressed snapshot. The checkpoint in model.bnet.b64
decodes to Boros model.bnet, with digest in report.json.

```sh
python archive.py
python score.py | diff - results.txt
python blind.py
```

For training put [Boros at 09a130a](https://github.com/RattleSolana/boros/tree/09a130a8bb7bd44781cc690d7bc270a6489f7969)
on PYTHONPATH, then run python train.py and python archive.py to check the scores.
For source replay place extracted humanize tag archives in /tmp/ctx5/humanize-VERSION.
The collector supplies missing wheel version metadata. Run python collect.py /tmp/ctx5,
python cli.py, python excerpts.py and python archive.py in that order. These require
a full Git checkout with both compiler revisions and g++. See LICENSE-humanize for the patches.
