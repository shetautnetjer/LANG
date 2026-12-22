# CTX-04 pilot · Archive selection and stale reads

Source: LANG-01 at 3e2251bb481977d539c39ca82187109bb52f8d55, ctx03/events.json and trial.py.
Six fresh agent runs on synthetic service limits, three distinct scenarios. No user chat or private tool output.
This is an archive-selection benchmark, not yet a benchmark for summarizing long coding sessions.

Run python ctx04/build.py to validate receipts and files, --write to regenerate.
With tiktoken 0.14.0 add --measure for the o200k_base proxy. Six shared-state payloads
totaled 7,421 tokens versus 58,302 repeating state per question (87.3% reduction).
These are serialized text counts only. No provider calls or billed usage.

* requests.jsonl contains one pre-read state per participant with 18 binary questions.
  Pass only state and questions to a decision model. Ignore metadata. Use a fresh context per line.
* labels.jsonl is evaluator-only. Join by session and row (one-based question ID).
  Target is the fixture oracle T (trust), A (amend), R (reopen unresolved).
  Observed inspect/skip and order describe the previous agent's behavior, not optimal actions.
  Evidence includes generated records even for skips. Only reveal selected records after freezing choices.
  There are 27 inspections and 81 skips. Always skipping gets 75% imitation accuracy.
* Keep matched pairs together. Train, validation and test have one pair each.
  This split is for smoke testing. It is far too small for a generalization claim.
  All actual changes carry a handover cue. Add unmarked changes and harmless alerts next.
* Compare selectors using the same downstream agent. Score correct decisions +5, errors -5,
  inspections -2 each. Also report false trust, latency and total billed tokens, including retries.
  Historical agents could inspect sequentially, whereas batched selectors precommit.

## Race model

With Java 21 and tla-python 0.4.1 run from the repository root:

```sh
tla-py ctx04/refresh.py
sed 's/pending == revision/pending != -1/' ctx04/refresh.py > /tmp/bad_refresh.py
tla-py /tmp/bad_refresh.py
```

The second command generates a deliberately broken variant. Expect the final check to fail.
TLC and the Python engine both found begin_read, amend, publish restores stale revision 0.
Checking the pending revision at publication passed all nine reachable states in the guarded model.
This requires an atomic check and publish in an implementation. The model has one pending slot,
one amendment, and no version reuse. It does not verify the real harness or factual truth.
