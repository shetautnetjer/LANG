# LANG-19 / PTAH-31 · Candidate equation calls and evidence

An agent proposes a typed call. LANG computes an exact rational result.
The host compares it with a separately prepared reference using Ptah's
contract 3. A verified crystal links a question digest, source and revision
to the rule, its version, operands, output unit and value. Keep the Ptah
receipt alongside it. This is an opt-in Python prototype alongside the
existing compiler. It does not change the compiler, SDK, harness or Ptah.

## Run from the repository root

Use Python 3.11+ and set PTAH to the absolute path of the native ptah CLI
built from [94c480c3](https://github.com/shetautnetjer/ptah/tree/94c480c3e51a437881c97c24888e61e266dc192b).
The verification adapter workflow builds that revision. With PTAH absent,
the native tests are skipped locally. Such a run cannot establish verification.

```sh
test -x "$PTAH"
python3 -O -m unittest -v lang19.test_crystal
python3 -m lang19.witness lang19/reference.json \
  ac2abda2d813228649beb9066152e02539a57807927e1576241bc5c92b0b3d08 \
  <lang19/demo.json
```

The [request](demo.json) and [reference](reference.json) use a prior of
1/10, sensitivity 9/10 and false positive rate 1/10. The two joint masses
are both 9/100. The result in `crystal.claim.value` is therefore "1/2".
Ptah's i64 value is the **rule code**, 2 here. The digest binds the entire
claim, including the fraction. Change only the source revision in the request
and expect exit 2 with no crystal. Treat every failure, missing receipt or
nonzero exit as an unresolved request. For arithmetic alone, send only the
inner claim without a value to `python3 -m lang19.compute`. That output is a
candidate and carries no receipt.

The host supplies a trusted reference path and an independently retained
pin. The pin is `lang18.audit.pack(lang19.crystal.scope(**oracle))` on
the expected envelope. Never accept a pin from the proposer. Both evidence
inventories in the pilot share one host. This checks typed equality, freshness
controls and agreement with a committed answer. It cannot establish source
authenticity, interpret intent, discover missing premises, authorize action
or verify a mistaken oracle. No reference means no verified crystal.

## Revision 1 input contract

| Rule | Arguments | Result and assumptions |
| --- | --- | --- |
| weighted | values, weights | Score, sum of products divided by positive total nonnegative weight |
| posterior | prior, sensitivity, false_positive | Probability of the condition given a positive observation, all inputs in [0,1] with nonzero evidence |
| expectation | values, probabilities | Utility, sum of products with nonnegative mass summing to 1 |
| evc | improved, current, cost | Utility, improved minus current minus nonnegative incremental cost |
| feasible | costs, utilities, budget | Maximum feasible utility, nonnegative costs and budget, ties or no feasible action defer |

Each scalar is a reduced rational string, at most 16 digits per component.
Vectors have 1–32 entries and paired lengths must agree. The caller is
responsible for supplying compatible units and explicit probabilities.
There is no implicit unit conversion. Extra fields, unsupported versions,
duplicate JSON keys and requests over 16 KiB fail closed.

## Recovered logic

- [LANG-09](https://github.com/shetautnetjer/LANG/blob/cb6497ee67d17dd0fecb70b37180454ce2d83628/lang09/invalidate.py)
  supplies the dirty seeds, changed-edge destinations and union of old and new
  edges. A worklist replaces the historical external state solver. Missing
  inputs or cycles on a target's dependency path force rechecking. The test
  compares all 64 x 64 ordered four-node DAG pairs with five single edits
  against a full structural rebuild.
- [LANG-17](https://github.com/shetautnetjer/LANG/blob/cb6497ee67d17dd0fecb70b37180454ce2d83628/lang17/study17.py)
  supplies the advisory OR observed dependency guard. A recommendation can
  add a check. It cannot clear a required one. Changed inputs invalidate
  reuse. Recompute with a fresh host reference and retain the prior receipt.
  This pilot always calls Ptah, including on unchanged claims.

## Learning pilot

Training is optional. Use Boros revision
`7dd8012d1d838d85ed5815150e64df8882b7c8b2` with its Rattle runtime.
Prepend its checkout to PYTHONPATH before the LANG root and use Python's
-P flag so LANG's verify.py does not shadow Boros' verify package.
Keep output outside the worktree. Provide a new directory for model state.
The trained ranker is research-only. Its raw argmax can break ties by class
order. It must never issue a receipt or run an action.

```sh
export PYTHONPATH="$BOROS_ROOT:$PWD"
python3 -P -m lang19.router "$RUN/model"
python3 -P -m lang19.blind "$RUN/model" "$RUN/prompts.json" "$RUN/picks.json"
python3 -P -m lang19.study "$RUN" "$RUN/replay.json" "$PICKS_SHA" "$KEY_SHA"
```

Use a JSON array of question strings and a separate hidden.jsonl with aligned
question and label objects, 12 per class including defer. Record the key
digest before prediction. Record the picks digest before seeing the key.
The ranker trains on 72 examples × 6 candidates, using cue counts and
leave-one-out lexical similarity. The independent synthetic wording was
withheld from the training process. The first pilot attaches numeric fixtures
by class only after the predictions have been frozen. It tests routing and
fixture arithmetic separately.

For a second set use the same blind step with the original model and fresh
paths. Run `python3 -m lang19.followup FRESH FIRST_PROMPTS` before scoring,
then `python3 -m lang19.adjudicate FRESH OUT LOCKED_SHA KEY_SHA FREEZE_SHA`.
Use five problems per class with args, unit and value annotations. The hybrid
uses abstention and tie checks, prefers a unique nearest posterior, then a
unique cue winner. This rule was chosen after the first pilot. Only the
second pilot tests it on unseen prompts. Operands come from annotations,
not a natural-language parser. Private holdouts, weights and traces are
excluded. Hosted CI reproduces the public controls, not the private trials.

| Method | First, 60 solvable | First, 12 abstentions | Fresh, 25 solvable | Fresh, 5 abstentions |
| --- | ---: | ---: | ---: | ---: |
| Boros | 47 | 10 | 19 | 1 |
| Cue count | 50 | 0 | 21 | 0 |
| Nearest example | 45 | 0 | 19 | 0 |
| Hybrid | — | — | 20 | 1 |

The first posterior result was 4/12 for Boros and 10/12 for nearest
example. On the fresh set Boros confused three of five posteriors with
expectations. It missed four of five underspecified tasks. No learned
policy qualifies for automatic selection. The host had the answer keys
and withheld mismatched selections. These small, balanced synthetic samples
do not establish performance on open-ended tasks.
