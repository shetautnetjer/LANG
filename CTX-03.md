# CTX-03 · When should an agent open the archive?

Six fresh agent contexts completed three matched pairs. Feedback agents inspected half as many records with equal observed final accuracy. This is an in-context learning pilot with synthetic service limits. No weight updates or evidence of durable learning.

| Participant | Labels | Initial /12 | Blind /18 | Reads | Final /18 | Points | Input tokens | All records |
|---|---|---:|---:|---:|---:|---:|---:|---:|
|0|yes|5|15|3|18|84|544|904|
|1|no|3|8|6|18|78|607|895|
|2|no|12|15|6|18|78|607|895|
|3|yes|5|15|3|18|84|544|904|
|4|yes|0|15|3|18|84|545|905|
|5|no|0|0|6|18|78|607|895|

## CRYSTAL-05 · Feedback and retrieval

Adjacent pairs saw the same rows. Each channel had a local convention rotated across pairs. After submitting 12 guesses, one participant per pair received adjudicated actions. Both froze 18 new predictions before seeing any archive record. A correct final action earns 5, an error loses 5 and each inspection costs 2. T keeps the binding value, A adopts its replacement, R leaves conflicting authority unresolved. Inspecting a record is separate from selecting R.

Feedback agents correctly predicted 45/54 before retrieval versus 23/54 for controls. They opened every handover and no ordinary records. Controls also sampled one ordinary record per channel. Each group ended at 18/18 per action. A simple majority per channel learned from labels with a fixed handover lookup rule also matched the feedback group. This suggests a cheap comparator for the harness.

Successful tool return texts only, tokenized separately with o200k_base. Includes instructions inside packets and feedback. Excludes tool wrappers, shell formatting, retries, system prompts, model outputs and reasoning. Read-all is a calculated payload baseline, not another agent arm. Feedback used 1,633 tokens versus 2,713 read-all (39.8% saved) and 1,821 for selective controls (10.3% saved). Controls would use 2,685 read-all. No billing inference.

The effective sample is three pairs with shared tasks. Instructions isolated agents in a shared filesystem without technical sandboxing. One control guessed the entire initial convention. Every handover was marked and changed the answer. Next test should hide some changes, include harmless handovers and vary read costs. Track false trust and unresolved cases separately before enabling automatic amendments.

## CRYSTAL-01 through 04

1. A strict parser extracted action, binding where applicable, source digest, scope and revision for 54 records. It abstained on 162 qualified or malformed variants. The word signed is synthetic. This tests neither real signatures nor unrestricted natural language.
2. On 10,000 boundary inputs, LANG-01's C++ Bin agreed with an independent range predicate. Nested corruptions before hashing at 100, 10 and 1 wrong verdicts yielded zero hash alerts. A fixed random 10% audit caught 7, 1 and 0. Full C++ replay caught all injected flips. This single seed tests recorded verdicts, not bugs shared by the verifier and reference.
3. Storage and text measurements on the 24-event CTX-02 trace follow below. Binary archives round-trip exactly. Minified and indexed representations preserve JSON values. The eight current cards omit history and evidence, so use them only with a retrievable source index.
4. An in-memory parent-linked snapshot lowers the product cap from 32767 to 32766 while the compiler limit holds. Three of five derived nodes recomputed, matching full replay. All four single-input edits matched full replay and four missing inputs failed closed. Dependencies are declared manually and rule versions must change with their logic. No speed claim.

| Representation | Bytes | gzip | zstd 3 | Text tokens |
|---|---:|---:|---:|---:|
| Trace |12110|2303|2233|6071|
| Minified array |11647|2291|2221|5625|
| Indexed fields |10921|2324|2277|5835|
| Latest cards only, lossy |554|318|329|160|

## Replay

Run setup.sh and check.sh from repository root first. CI replays the stored decisions and tests the CPU fixtures. For token counts, install tiktoken 0.14.0 in a separate Python environment with access to the o200k_base vocabulary.

```sh
python ctx03/crystals.py --measure
python ctx03/score.py --measure
```

Omit --measure for offline checks. events.json contains submitted choices and response hashes. Replay validates ordering and payloads against trial.py. It does not launch new agents. For new participants use a fresh temporary environment per participant and expose only the protocol commands, keeping labels and scorer private.
