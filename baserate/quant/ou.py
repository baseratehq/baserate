"""Ornstein-Uhlenbeck mean reversion (Uhlenbeck & Ornstein, 1930): dX = θ(μ − X) dt + σ dW.

Sampled daily, an OU process is an AR(1): X_t = a + b · X_(t-1) + e, with b = exp(−θ). So θ = −ln(b), the
long-run mean is a / (1 − b), and a gap from the mean halves in ln(2) / θ days. ``fit`` estimates them by least
squares. On short samples b is biased low (mean reversion looks faster than it is), which is one of the ways a
pairs backtest flatters itself.
"""
from __future__ import annotations

import numpy as np


def fit(x) -> dict:
    """AR(1) fit of a daily series. ``theta`` and ``half_life`` are None when the fit shows no mean reversion."""
    x = np.asarray(x, float)
    x0, x1 = x[:-1], x[1:]
    b, a = np.polyfit(x0, x1, 1)
    resid = x1 - (a + b * x0)
    out = dict(a=float(a), b=float(b), sigma=float(resid.std(ddof=2)), theta=None, half_life=None, mean=None)
    if 0 < b < 1:
        theta = -np.log(b)
        out.update(theta=float(theta), half_life=float(np.log(2) / theta), mean=float(a / (1 - b)))
    return out


def half_life(b: float) -> float:
    """Half-life in steps of an AR(1) with coefficient b (0 < b < 1)."""
    return float(np.log(2) / -np.log(b))
