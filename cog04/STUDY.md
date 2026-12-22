# COG-04 research notes

**The decision is about a particular job, version and budget.** A component can improve a prediction, change the order of work, or finish a job within a deadline. Those are three different claims. Only the first two were tested on builds. The numerical study measured the third in iterations.

## NablaPO and what a compiler can actually teach us

[The paper](https://arxiv.org/pdf/2611.39503) and [reference implementation](https://github.com/sailab-ai/NablaPO) use gradients through differentiable environments. They limit unusually large per-example gradients relative to a batch median and fit a policy to fixed action targets across several optimization steps. A discrete C++ compile and a test exit code provide observations. We have no derivative of either with respect to an edit.

We used a differentiable decision downstream of the compiler. Once a training revision has actually been tested, we know its failing set $F$. Assign check $i$ an exponential clock with rate $s_i=\exp z_i$. Ordering clocks gives a Plackett–Luce sample. Each passing check incurs one unit of delay if its clock beats every failing clock. By linearity of expectation the normalized loss is

$$
D(z,F)=\frac1{14}\sum_{i\notin F}\frac{s_i}{s_i+\sum_{j\in F}s_j}.
$$

The sum is over passing checks on a failing build. Clean builds cannot teach this conditional objective. Every passing check has derivative $p_i(1-p_i)/14$ with respect to its own logit, where $p_i$ is the fraction in the sum. Each failing check receives the negative total of these derivatives weighted by its share of the failing rates. This objective measures position, with equal costs and no parallelism. At evaluation we sort scores deterministically with stable ties.

[optimizer.py](optimizer.py) checked the gradient by central differences. The maximum absolute discrepancy was below $4\times10^{-12}$. Training used 18 failing revisions. A linear model with source × test interactions took eight updates, four regression steps per frozen target. The target bounds each example's displacement. The realized update also has separate parameter and score norm limits. The three-times-median gradient cap never activated. There is no evidence here that clipping helped.

We accepted checkpoints with strictly fewer earlier passing checks on the four failures in the selection window. Steps 0, 1 and 5 survived. Both step 5 and the final step 8 needed 17 checks in aggregate to observe 16 first failures on Gamma. File history needed 18. The earlier checkpoint saved training steps in principle, although the experiment computed the full path. In the prospective Delta replay the entire gain was one position for test_work_history on edit 02. The same check was ranked first by history and this ranker on every Delta edit. See [optimization trace](models/proxy.json), [Gamma](research.json) and [Delta](live.json).

**Next test.** Freeze a cost-weighted objective on independent prior runtimes. Replace the unit cost of each passing check by its expected duration. Include the expected duration of the first failing check, weighted by its share of total failing rates. Then run competing orders on clean isolated build copies in randomized order. Record actual time to first failure, final suite status and full compute cost. Do not use test-set timings as input.

## PDE-JEPA and separating shared dynamics from local response

[PDE-JEPA](https://arxiv.org/pdf/2609.34715) learns predictive latent representations, aligns trajectory geometry with physical evolution and separates shared evolution from a parameter-dependent response. [Reference code](https://github.com/Tanpig-X/PDEJEPA). The transferable question is whether shared behavior plus a small local correction beats relearning an entire predictor in every context.

Our supervised analogy removed explicit source ID and the hand-authored affinity flag before fitting a shared Boros network per task. For each file we learned a ridge correction to its errors using an intercept, the 12 hidden activations and target identity, with penalty 2. Unseen file contexts get no correction. We neither trained a temporal JEPA nor matched trajectory geometry. Edits all start at the same base, so their order does not describe physical time.

| Test prediction, lower squared error is better | Gamma | Delta |
|---|---:|---:|
| Shared only | 0.06402 | 0.06466 |
| Shared plus file correction including hidden activations | 0.04277 | 0.04803 |
| Shared plus file correction using just intercept and target ID | 0.04277 | 0.04653 |
| File history | 0.04394 | 0.04501 |

The last correction comparison is [exploratory](controls.json). Removing hidden features from the correction leaves the shared network intact. Context matters. Extra learned features in this particular correction did not improve test ordering. On binary-change prediction the full correction did beat history on Delta by 0.00202, below the predeclared margin, and lost on Gamma. No uniform win. To test the representation learning claim directly, collect true parent-child build sequences with configuration changes, hold out complete source families and toolchains, and forecast intermediate build states at several horizons. Compare the shared and conditional models with identical observations and capacity controls.

## NeDO and a check against the remaining budget

[NeDO](https://zhoujingyu.com/nedo/) interleaves learned iterative optimization with numerical constraints in deformable simulation. [Reference code](https://github.com/zhojyu/nedo). We tested the narrower idea that a proposed correction must face an independent numerical check. The solver study uses a learned linear map and the SDK's iterative-correct command. It does not train Boros, NeDO or a cloth simulator.

For a 16-point Dirichlet diffusion problem take $A=D^T\operatorname{diag}(k)D+mI$. Fit a single $M$ on 32 matrices by minimizing mean squared Frobenius error of $I-AM$ without solution labels. From zero, propose $x' = x + M(b-Ax)$. The SDK checks residual decrease and can replace a failed proposal with a gradient step. Recompute each final residual independently using NumPy. A unit right-hand side must reach $2\times10^{-7}$ within 24 steps.

| Method | Familiar coefficients, converged / 24 | Median steps on successes | Shifted coefficients, converged / 24 |
|---|---:|---:|---:|
| Conjugate gradient (CG) | 24 | 16 | 24 |
| Gradient descent | 0 | — | 0 |
| Learned correction | 24 | 6 | 0 |
| Learned with step checks | 24 | 6 | 0 |
| Inverse of mean training matrix with checks | 24 | 6 | 0 |

Under shift, the upper coefficient rose from 1.1 to 3.1 and the mass fell from 0.30 to 0.03. Verification rejected 301 of 576 learned proposals. It reduced the median final residual from about 7,708 to 0.00825. All 24 still missed the target. A classical preconditioner matched the familiar-domain step count. See [solver](numerical/solver.py) and [compressed raw results](numerical/solver.json.gz.b64).

For an unmodified learned update, $r'=(I-AM)r$. In exact arithmetic a sufficient initial test for a budget of $B$ iterations is

$$
q^B\lVert r_0\rVert_2 \le \epsilon(1+\lVert b\rVert_2),
\qquad q=\lVert I-AM\rVert_2.
$$

On [72 further matrices](numerical/route.json), select the learned correction only when it passes that test. It handled 24 systems and CG handled 48. All converged. Always using the checked learned correction solved 25 of 72. Always using CG solved 72. This rule conservatively deferred one learnable case. The matrix norm was evaluated numerically by singular value decomposition. Floating-point evaluation is not a formal certificate, and a dense decomposition can cost more than solving the system.

A [post hoc alternative](numerical/cheap.py) upper bounds $q$ by $\sqrt{\lVert E\rVert_1\lVert E\rVert_\infty}$ with $E=I-AM$. For this tridiagonal $A$, forming the product by shifting rows of $M$ and summing absolute rows and columns takes quadratic work in grid size. On the same 72 systems this selected the learned correction 14 times and CG 58 times with [72 successes](numerical/cheap.json). The bound is more conservative. Neither implementation establishes a wall-clock speedup. With changing operators or nonlinear corrections, a single fixed-matrix bound would need a new justification.

## Soma and ReJEPA

[Soma](https://github.com/xirtus/soma) describes preserving exact evidence separately from learned weights and using external verifiers before consolidation. We stored ordered outcomes, source hashes, decision windows and immutable candidate snapshots so a retiring specialist loses its advisory role without erasing its training history. Replaying the host verifies the binding to observed examples. This does not validate Soma's wider architecture or performance claims.

[ReJEPA](https://arxiv.org/abs/2611.31910) motivates smoothly bounded prediction gradients. We used twice the elementwise log-cosh loss, with gradient $2\tanh(e)$ and the same local curvature at zero as squared error. With the same seed and batches, Gamma test squared error rose from 0.04947 to 0.05085 and first hits stayed at 12 of 16. This is a supervised small-network comparison. It says little about a latent video world model.

## Decision for the cognitive harness

Preserve precise execution receipts outside the predictor. Estimate value separately for each specialist role. Retire advice when a new version cannot clear the baseline margin. When an independent progress bound exists, compare it to the remaining budget before spending the work. A compiler test order has no such guarantee. Keep running the full suite there.
