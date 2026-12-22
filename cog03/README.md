# COG-03 · Which crystals need another look?

**Use recorded reads to decide what must reopen. Use a specialist to propose an order.** Two fresh workers found all 32 input-to-output relationships that could change a result. The C++ harness reopened 986 of 3,072 cached answers and recovered all 610 changes. The learned model alone left 108 stale answers. The experiment used two small, deterministic workflows created for this test.

| Source | Role |
|---|---|
| [C++ SDK](https://github.com/shetautnetjer/cognitive-sdk/tree/0d115b0b9e207ad89be254d9ed6c9478929b5d4c) | Compare a stored execution trace with a raw snapshot. Require another check when evidence is incomplete. |
| [C++ harness](https://github.com/shetautnetjer/cognitive-harness/tree/f2cf0d5c48c86d8f67345beb6f7f389bdde195e5) | Schedule up to two checks at a time and expose the specialist score separately from required work. |
| [Frozen plan](PLAN.md) and [test generator](lab.py) | Four development workflows, two held-out programs and deterministic transitions |
| [Case data](records.jsonl.gz.b64) and [measurements](results.json) | Inputs, scores, routing choices, actual dispatch waves and answers that changed |

## What the harness could see

The examiner created a print-shop calculator and a harvest calculator. Each has ten integer inputs and six stored outputs. No dependency declarations, change lists, expected answers, test labels or new execution traces were supplied to the decision model. It could compare old observations with the new raw input values. The Python host intercepted reads through a callback. The native SDK audited them. This setup does not instrument arbitrary C++ processes.

Two fresh Codex investigators each got 96 black-box calls on a single workflow. Neither was given the programs, read traces or answer keys. Instructions separated work on a shared host. Both [U](field/u/explore.py) and [V](field/v/explore.py) used controlled input changes and supplied witness pairs. The harness team separately used eight random contexts and ten single-field interventions per context, 88 calls per workflow, to estimate sensitivity. Both agent logs replayed exactly.

The examiner identified 34 possible reads. After the blind run, [exhaustive checks](controls.py) explored read paths and enumerated 214,320 assignments over the relevant input subsets. Two values always canceled out arithmetically. The investigators recovered the remaining 15 and 17 functional dependencies with no extra ones. These finite domains permit exhaustive confirmation. This result has no general guarantee for new programs.

## Reopening and ordering

Of 512 transitions, 348 changed at least one answer. The same 3,072 decisions were scored under each policy. A stale answer is a changed output that the policy would leave unchecked. First hit measures whether the first check reached a changed output, out of the 348 affected transitions.

| Policy | Rechecks | Stale answers | Transitions with misses | First hits |
|---|---:|---:|---:|---:|
| Trust all stored answers | 0 | 610 | 348 | 0 |
| Recompute all in ID order | 3,072 | 0 | 0 | 88 |
| Agent-discovered dependency sets | 1,074 | 0 | 0 | 249 |
| Effects from 88 automatic probes per workflow | 923 | 30 | 28 | 258 |
| Recorded reads, ID order | 986 | 0 | 0 | 265 |
| Boros alone at 0.5 | 659 | 108 | 93 | 264 |
| Recorded reads, sensitivity order | 986 | 0 | 0 | **308** |
| Recorded reads, Boros order | 986 | 0 | 0 | 304 |

The C++ harness ran the Boros-ordered checks in 616 waves. For every transition the driver replaced each refreshed trace, waited for stability and checked all final values against a full replay. Other policies are counterfactual selections on the same observations. Both ranked approaches found a changed output within the first two checks on 342 affected transitions. Sensitivity orders by how often a probe changed the output, then by effect magnitude. It is the default. The difference of four first hits is small and applies only to these workflows.

The 67.9% reduction counts repeated output evaluations after setup. Charging each calibration call as six more output evaluations gives 2,042 total for the ranked approaches, 33.5% below 3,072. Agent probing plus its rechecks costs 2,226 evaluations. Plain read checks do not intrinsically require calibration. These counts omit initial cache population, instrumentation, training, agent costs, and the evaluation oracle. No wall-clock or monetary savings were measured.

## What can still go wrong

A branch switch kept the numeric result at zero but changed which inputs mattered. On the next edit the right result became four. Replacing the read set caught it. Updating values on the old keys alone missed it. Another control changed an external input that never appeared in the recorded observations. Falsely marking that evidence complete produced an incorrect stable decision. Marking coverage unknown forced a recheck. [Control results](controls.json) include both cases. An independent environment fingerprint and trustworthy coverage remain prerequisites. Unknown sources stay unresolved until checked.

## CPU specialist and PyTorch

Boros portable regression used ten features from prior reads, current values and historical probes. Training used 4,914 rows and grouped internal testing used 1,230. The 10–12–1 network has 145 parameters. [Training report](fit.json), [Boros checkpoint](model.bnet.b64) and [portable weights plus 3,072 parity cases](export.json.gz.b64) are included. Predictions at 0.5 are experimental decisions, not calibrated probabilities. The C++ path matched portable Python exactly on this host. No native Rattle proof ran.

An independent PyTorch 2.9.1 CPU inference replay matched all threshold decisions. [Retraining](torch_train.py) used the same initialization, grouped split, batch order and learning rate for 3,080 updates. Maximum parameter difference was 1.28e-15 and maximum score difference was 5.56e-16 with zero decision flips. This is numeric agreement for one recipe. It does not transfer Boros proof guarantees to PyTorch. [Results](torch_train.json) and the [optional inference checker](torch_bridge.py) include the parity threshold. CUDA was not run. The adapters expose an explicit device switch for later testing and do not alter upstream Boros.

## Research links

- [Soma](https://github.com/xirtus/soma) describes a Rust runtime with a frozen core, replaceable specialists, an exact archive and external verification. COG-03 shares that separation of duties. Our distinctive experiment here is to measure how often a specialist would leave an obsolete fact untouched, then keep the authority to reuse outside the learned scorer. We did not test Soma's performance claims.
- [ReJEPA](https://arxiv.org/abs/2611.31910) motivated a [post-study loss comparison](loss_test.py). We used twice log-cosh on standardized residuals so the curvature near zero matched squared error. The three matched initializations averaged 81 misses versus 101.7, with 726 versus 675.3 checks. Mean RMSE worsened from 0.2413 to 0.2461. This is a threshold tradeoff. This small regression test does not reproduce the paper's world models or establish a better general loss. [All six runs](loss_test.json).
- [NablaPO](https://github.com/sailab-ai/NablaPO) differentiates through a simulator in JAX. A possible experiment is to model a continuous scheduling cost and compare its predictions with real discrete runs. There is no gradient through arbitrary compiler exits here.
- [Jaxolotl](https://arxiv.org/pdf/2609.38065) evaluates instructions over time. A useful next task is to score whole histories, including a branch switch, a later edit on a newly active input and the obligation to refresh before dependent work proceeds.
- [Boros at the research pin](https://github.com/RattleSolana/boros/tree/09a130a8bb7bd44781cc690d7bc270a6489f7969) provides the CPU reference. Keep a portable replay for candidate accelerators and measure throughput including device transfers.

## Reproduce

Use Python 3.12, Linux, C++20, CMake, Ninja and the pinned Boros source. Use a disposable checkout since the replay regenerates result files. Place cognitive-sdk, cognitive-harness, boros and LANG-01 as siblings. From their parent run

```sh
cmake -S cognitive-harness -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DCOGNITIVE_SDK_SOURCE_DIR="$PWD/cognitive-sdk"
cmake --build build -j4
ctest --test-dir build --output-on-failure
export PYTHONPATH="$PWD/boros${PYTHONPATH:+:$PYTHONPATH}"
BIN="$PWD/build/adi-harness"
SRC="$PWD/cognitive-harness"
cd LANG-01/cog03
bash check.sh "$BIN" "$SRC"
```

Set WITH_TORCH=1 to also run the optional PyTorch CPU checks with PyTorch installed. The full script exercises the earlier COG-01 and COG-02 regressions, validates fresh probe logs, retrains and checks the generated C++ weights against the committed header. Decode the observation log with `base64 -d records.jsonl.gz.b64 | gzip -dc`. Run training from this subdirectory to avoid shadowing the Boros verify package with the top-level LANG-01 module.
