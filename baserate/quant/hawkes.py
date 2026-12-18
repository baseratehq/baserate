"""Hawkes process (Hawkes, 1971): events that make more events, like aftershocks.

    λ(t) = μ + Σ_{t_i < t} α · exp(−β (t − t_i))

μ is the background rate, α the jump in intensity after each event, β how fast it fades; α/β < 1 keeps the
process from exploding (it is the average number of "children" per event). Time here is in trading days.

``fit`` maximises the exact log-likelihood (Ozaki, 1979), with the usual recursion for the sum, by a small
Nelder-Mead search over log-parameters (no optimisation library needed).
"""
from __future__ import annotations

import numpy as np


def loglik(times, horizon: float, mu: float, alpha: float, beta: float) -> float:
    """Log-likelihood of event times (sorted, in [0, horizon]) under an exponential-kernel Hawkes process."""
    t = np.asarray(times, float)
    if mu <= 0 or alpha < 0 or beta <= 0:
        return -np.inf
    a, ll, prev = 0.0, 0.0, None
    for ti in t:
        if prev is not None:
            a = np.exp(-beta * (ti - prev)) * (1.0 + a)
        ll += np.log(mu + alpha * a)
        prev = ti
    ll -= mu * horizon + (alpha / beta) * np.sum(1.0 - np.exp(-beta * (horizon - t)))
    return float(ll)


def _nelder_mead(f, x0, step=0.5, iters=2000, tol=1e-10):
    n = len(x0)
    pts = [np.asarray(x0, float)] + [np.asarray(x0, float) + step * np.eye(n)[i] for i in range(n)]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = np.argsort(vals); pts = [pts[i] for i in order]; vals = [vals[i] for i in order]
        if abs(vals[-1] - vals[0]) < tol:
            break
        centre = np.mean(pts[:-1], axis=0)
        refl = centre + (centre - pts[-1]); fr = f(refl)
        if fr < vals[0]:
            exp_ = centre + 2 * (centre - pts[-1]); fe = f(exp_)
            pts[-1], vals[-1] = (exp_, fe) if fe < fr else (refl, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = refl, fr
        else:
            con = centre + 0.5 * (pts[-1] - centre); fc = f(con)
            if fc < vals[-1]:
                pts[-1], vals[-1] = con, fc
            else:
                pts = [pts[0] + 0.5 * (p - pts[0]) for p in pts]; vals = [f(p) for p in pts]
    return pts[int(np.argmin(vals))]


def fit(times, horizon: float) -> dict:
    """Maximum-likelihood μ, α, β (with α/β < 1 enforced)."""
    t = np.asarray(times, float)
    if len(t) < 5:
        raise ValueError("need at least 5 events to fit a Hawkes process")
    base = len(t) / horizon

    def neg(x):
        mu, alpha, beta = np.exp(x)
        if alpha / beta >= 0.999:
            return 1e12
        return -loglik(t, horizon, mu, alpha, beta)

    x = _nelder_mead(neg, np.log([base * 0.5, 0.5, 1.0]))
    mu, alpha, beta = np.exp(x)
    return dict(mu=float(mu), alpha=float(alpha), beta=float(beta), branching=float(alpha / beta), n_events=len(t))


def intensity(event_days, n_days: int, mu: float, alpha: float, beta: float) -> np.ndarray:
    """λ at each day 0..n_days-1, counting events up to and including that day (known by its close)."""
    lam = np.empty(n_days)
    ev = np.zeros(n_days)
    ev[np.asarray(event_days, int)] = 1.0
    excite = 0.0
    decay = np.exp(-beta)
    for d in range(n_days):
        excite = excite * decay + alpha * ev[d]
        lam[d] = mu + excite
    return lam


def simulate(mu: float, alpha: float, beta: float, horizon: float, rng: np.random.Generator) -> np.ndarray:
    """Event times by Ogata's thinning, for tests."""
    t, out, excite = 0.0, [], 0.0
    while True:
        lam_bar = mu + excite
        w = rng.exponential(1 / lam_bar)
        excite *= np.exp(-beta * w); t += w
        if t > horizon:
            return np.array(out)
        if rng.random() * lam_bar <= mu + excite:
            out.append(t); excite += alpha
