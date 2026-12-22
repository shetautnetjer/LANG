"""COG-04 research track. Score checks by X @ w, descending. Run every check.

Borrowed from the NablaPO idea are clipped action gradients and repeated
regression to a frozen target. This is an offline linear ranker using known
training outcomes and an analytic ordering loss. There is no environment
rollout, compiler gradient, calibration or reproduction of NablaPO.
"""

import numpy as np


def _delay(z, fail):
    """Normalized expected delay and its logit gradient per failing revision.

    Plackett-Luce ordering is a race of exponential clocks with rates exp(z).
    Each passing check contributes its probability of beating all failures.
    Differentiating its sigmoid gives a positive derivative for its own score
    and the opposite derivative split among failures by their relative rates.
    """
    masked = np.where(fail, z, -np.inf)
    log_mass = np.logaddexp.reduce(masked, axis=1, keepdims=True)
    failure_share = np.exp(masked - log_mass)
    p = np.where(fail, 0., np.exp(-np.logaddexp(0., log_mass - z)))
    slope = p * (1. - p) / 14.
    return p.sum(axis=1) / 14., slope - failure_share * slope.sum(axis=1, keepdims=True)


def _check_gradient(z, fail):
    """Central differences for all 15 coordinates of every independent row."""
    _, exact = _delay(z, fail)
    h = 1e-5
    numeric = np.stack([(_delay(z + delta, fail)[0] - _delay(z - delta, fail)[0])
                        / (2 * h) for delta in h * np.eye(15)], axis=1)
    return float(np.max(np.abs(exact - numeric)))


def fit_proxy(X, Y, steps=8):
    """Fit on [revision,15,feature] X and binary [revision,15] failure labels.

    Return independent weight vectors (including zero) and JSON diagnostics.
    Each frozen target moves at most one logit L2 unit per revision, with
    the strongest clipped signal moving exactly one. Also cap each realized
    update at one unit both in parameter norm and per-row centered logit norm.
    """
    X, Y = np.asarray(X, dtype=float), np.asarray(Y)
    if X.ndim != 3 or X.shape[1] != 15 or not X.shape[2] or Y.shape != X.shape[:2]:
        raise ValueError("expected X[n,15,d] and Y[n,15] with d > 0")
    if not np.isfinite(X).all() or not np.isin(Y, [0, 1]).all():
        raise ValueError("expected finite features and binary failure indicators")
    if not isinstance(steps, (int, np.integer)) or steps < 0:
        raise ValueError("steps must be a nonnegative integer")
    use = Y.any(axis=1)
    if not use.any():
        raise ValueError("delay is conditional on at least one failing revision")
    fail = Y[use].astype(bool)
    # Common score shifts cannot affect an ordering. Subtract the first check
    # before centering to make exactly constant features exactly zero.
    features = X[use]
    features = features - features[:, :1]
    features -= features.mean(axis=1, keepdims=True)
    A = features.reshape(-1, X.shape[2])
    lipschitz = np.linalg.norm(A, ord=2) ** 2
    weights = [np.zeros(X.shape[2])]
    z = features @ weights[0]
    losses, gradient = _delay(z, fail)
    history = [float(losses.mean())]
    records = []
    inner_steps = 4
    for _ in range(steps):
        norms = np.linalg.norm(gradient, axis=1)
        active = norms > 0.
        cap = 3. * np.median(norms[active]) if active.any() else 0.
        target = np.zeros_like(gradient)
        delta = np.zeros_like(weights[0])
        if cap > 0. and lipschitz > 0.:
            clipped = gradient * (cap / np.maximum(norms, cap))[:, None]
            target = -clipped / min(cap, norms.max())
            # Fit the displacement from the current scores. The target remains
            # fixed for all four least-squares steps with step size 1/||A||².
            for _ in range(inner_steps):
                delta += (A.T @ (target.ravel() - A @ delta)) / lipschitz
            delta /= max(1., np.linalg.norm(delta),
                         np.linalg.norm(features @ delta, axis=1).max())
        weights.append(weights[-1] + delta)
        z = features @ weights[-1]
        losses, gradient = _delay(z, fail)
        history.append(float(losses.mean()))
        records.append(dict(clip_threshold=float(cap), clipped_rows=int((norms > cap).sum()),
                            weight_step=float(np.linalg.norm(delta)),
                            max_logit_step=float(np.linalg.norm(features @ delta, axis=1).max())))
    error = _check_gradient(z, fail)
    return weights, dict(failing_revisions=int(use.sum()), loss_history=history,
                         inner_steps=inner_steps, updates=records, max_abs_fd_error=error,
                         gradient_check_passed=error < 1e-8)


if __name__ == "__main__":
    import json

    y = np.zeros((5, 15), dtype=bool)
    for i, k in enumerate((1, 2, 12, 15, 0)):
        y[i, :k] = True
    x = np.broadcast_to(np.eye(15), (len(y), 15, 15))
    baseline, grad = _delay(np.zeros((4, 15)), y[:4])
    np.testing.assert_allclose(baseline, [0.5, 13/42, 3/182, 0.])
    np.testing.assert_allclose(grad.sum(axis=1), 0., atol=1e-15)
    ws, report = fit_proxy(x, y)
    assert len(ws) == 9 and report["failing_revisions"] == 4
    assert report["gradient_check_passed"] and report["loss_history"][-1] < report["loss_history"][0]
    assert all(max(r["weight_step"], r["max_logit_step"]) <= 1. + 1e-12 for r in report["updates"])
    imbalanced = y[[0, 2, 2, 2, 2]]
    assert fit_proxy(x, imbalanced, steps=1)[1]["updates"][0]["clipped_rows"] == 1
    for a, b in ((np.ones_like(x), y), (x, np.ones_like(y))):
        assert not np.any(fit_proxy(a, b)[0])
    print(json.dumps(report, allow_nan=False))
