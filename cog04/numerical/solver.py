"""COG-04. Run python solver.py /absolute/path/to/adi-cog > solver.json."""
import json
import os
import subprocess
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

N, TRAIN, TEST, CAP, TOL = 16, 32, 24, 24, 1e-7
SEED, STEPS, RATE = 404, 1200, 0.04
DOMAINS = {"same": (0.90, 1.10, 0.30), "shifted": (0.90, 3.10, 0.03)}
I = np.eye(N)
D = np.diff(np.pad(I, ((1, 1), (0, 0))), axis=0)  # Dirichlet ends


def draw(rng, domain):
    low, high, mass = DOMAINS[domain]
    k = rng.uniform(low, high, N + 1)
    return D.T @ (k[:, None] * D) + mass * I


def fit(batch):
    # Mean squared one-step residual for isotropic residual vectors.
    # Precompute quadratic gradient factors. No solution vectors or inverse labels.
    H, B = (batch @ batch).mean(axis=0), batch.mean(axis=0)
    M = np.zeros_like(I)
    for _ in range(STEPS):
        M -= RATE * (H @ M - B)  # gradient scaled by N/2
    return M, float(np.square(batch @ M - I).sum() / (TRAIN * N))


def run(cli, A, b, method, M=None):
    request = dict(A=A.tolist(), b=b.tolist(), max_iters=CAP, tol=TOL,
                   method=method, step_size=0.0)  # GD uses exact line search
    if M is not None:
        request["precond_M"] = M.tolist()
    p = subprocess.run([cli, "iterative-correct"], input=json.dumps(request),
                       capture_output=True, text=True, timeout=10)
    r = json.loads(p.stdout)["result"]
    if p.returncode != (0 if r["ok"] else 1) or r["error"] not in ("", "residual_blowup"):
        raise RuntimeError(p.stdout)
    residual = float(np.linalg.norm(b - A @ np.array(r["x"])))
    hit = residual <= TOL * (1 + np.linalg.norm(b))
    if (not np.isclose(r["final_residual_norm"], residual, atol=1e-12, rtol=1e-10)
            or hit != (r["status"] == "converged")):
        raise ValueError("SDK result and independently evaluated residual disagree")
    out = {k: r[k] for k in ("iterations", "status", "rollbacks", "final_residual_norm")}
    out["residual"] = residual
    if method == "learned_verified":
        # SDK verified_steps also counts successful fallback directions.
        out["accepted_proposals"] = r["iterations"] - r["rollbacks"]
        out["accepted_fallbacks"] = r["verified_steps"] - out["accepted_proposals"]
    return out


def summary(cases, methods):
    counts = {}
    for name in methods:
        rows = [c["methods"][name] for c in cases]
        hits = [r["iterations"] for r in rows if r["status"] == "converged"]
        counts[name] = dict(
            converged=len(hits), diverged=sum(r["status"] == "diverged" for r in rows),
            max_iters=sum(r["status"] == "max_iters" for r in rows),
            median_iters_converged=float(np.median(hits)) if hits else None,
            median_residual=float(np.median([r["residual"] for r in rows])),
            iterations=sum(r["iterations"] for r in rows),
            above_initial=sum(r["residual"] > 1. for r in rows),
            rollbacks=sum(r["rollbacks"] for r in rows))
        if "accepted_proposals" in rows[0]:
            for key in ("accepted_proposals", "accepted_fallbacks"):
                counts[name][key] = sum(r[key] for r in rows)
    pairs = [(c["methods"]["cg"], c["methods"]["learned_verified"]) for c in cases]
    gains = [a["iterations"] - b["iterations"] for a, b in pairs
             if a["status"] == b["status"] == "converged"]
    return dict(methods=counts, both_converged=len(gains),
                verified_fewer_iters_than_cg_on_joint_hits=sum(g > 0 for g in gains),
                median_cg_minus_verified_iters_on_joint_hits=float(np.median(gains)) if gains else None,
                norm_below_one=sum(c["norm_I_minus_AM"] < 1 for c in cases),
                median_condition=float(np.median([c["condition"] for c in cases])))


def main(cli):
    rng = np.random.default_rng(SEED)
    batch = np.array([draw(rng, "same") for _ in range(TRAIN)])
    M, loss = fit(batch)
    # Separate classical control, never used to fit M.
    methods = dict(cg=("cg", None), gd=("gd", None),
                   learned_unverified=("learned_unverified", M),
                   learned_verified=("learned_verified", M),
                   mean_inverse_verified=("learned_verified", np.linalg.inv(batch.mean(axis=0))))
    report = dict(task="COG-04", n=N, train=TRAIN, test_per_domain=TEST, seed=SEED,
                  max_iters=CAP, tol=TOL, steps=STEPS, scaled_learning_rate=RATE,
                  objective="mean ||I - A M||_F^2 / n", initial_loss=1., final_loss=loss,
                  k_min_k_max_mass=DOMAINS, numpy=np.__version__, domains={},
                  family="A = D.T diag(k) D + mass I, Dirichlet 1D, iid uniform k",
                  rhs="unit-normalized iid standard Gaussian, zero initial guess",
                  criterion="||b - Ax||_2 <= tol * (1 + ||b||_2)",
                  residual="independent L2 norm, final_residual_norm from SDK",
                  control="mean_inverse_verified uses inverse of mean training matrix",
                  limits="One fixed grid and seed. Iteration counts do not measure speed.")
    for domain in DOMAINS:
        cases = []
        for i in range(TEST):
            A, b = draw(rng, domain), rng.standard_normal(N)
            b /= np.linalg.norm(b)
            rows = {key: run(cli, A, b, *args) for key, args in methods.items()}
            cases.append(dict(id=i, condition=float(np.linalg.cond(A)),
                              norm_I_minus_AM=float(np.linalg.norm(I - A @ M, 2)),
                              methods=rows))
        report["domains"][domain] = dict(summary=summary(cases, methods), cases=cases)
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main(sys.argv[1])
