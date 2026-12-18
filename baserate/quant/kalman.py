"""Kalman filter, local-level model (Kalman, 1960): a hidden level that random-walks, seen through noise.

    level_t = level_(t-1) + w_t,   w ~ N(0, q)        observed_t = level_t + v_t,   v ~ N(0, r)

Only the ratio q/r matters to the estimate. Each step: predict (P += q), then correct by the gain K = P / (P + r):

    estimate_t = estimate_(t-1) + K_t · (observed_t − estimate_(t-1))

The gain settles to a constant, and from then on the filter *is* an exponential moving average with alpha equal
to that gain (``steady_gain``). That is the honest comparison for any "Kalman trend" rule.
"""
from __future__ import annotations

import numpy as np


def local_level(y, q_over_r: float, p0: float = 1e6) -> tuple[np.ndarray, np.ndarray]:
    """Filtered level and gain for each observation (the estimate at t uses y up to and including t)."""
    y = np.asarray(y, float)
    est, gain = np.empty_like(y), np.empty_like(y)
    x, p = y[0], p0
    for t, obs in enumerate(y):
        p = p + q_over_r                      # predict (r = 1)
        k = p / (p + 1.0)                     # gain
        x = x + k * (obs - x)                 # correct
        p = (1 - k) * p
        est[t], gain[t] = x, k
    return est, gain


def steady_gain(q_over_r: float) -> float:
    """The gain the filter converges to: the positive root of K² / (1 − K) = q/r."""
    q = q_over_r
    return float((-q + np.sqrt(q * q + 4 * q)) / 2)


def ema_span(q_over_r: float) -> float:
    """The EMA span (pandas convention, alpha = 2 / (span + 1)) with the same steady-state weight."""
    return 2.0 / steady_gain(q_over_r) - 1.0
