"""Hurst exponent by rescaled range (Hurst, 1951; Anis & Lloyd, 1976, for the small-sample correction).

For blocks of n observations: R is the range of the cumulative deviations from the block mean, S the block's
standard deviation. Average R/S over the blocks, then E[R/S] ~ C · n^H across block sizes: H is the slope of
log(R/S) on log(n). H > 0.5 suggests persistence (trending), H < 0.5 anti-persistence, 0.5 no memory.

Plain R/S runs **high** on short series even for pure noise. The Anis-Lloyd correction subtracts what R/S would
be for independent noise at each block size, then adds back 0.5: ``corrected = 0.5 + slope(log R/S − log E_iid[R/S])``.
"""
from __future__ import annotations

from math import lgamma, pi, sqrt

import numpy as np


def _rs(x: np.ndarray, n: int) -> float:
    blocks = x[: len(x) // n * n].reshape(-1, n)
    dev = np.cumsum(blocks - blocks.mean(1, keepdims=True), axis=1)
    r = dev.max(1) - dev.min(1)
    s = blocks.std(1)
    ok = s > 0
    return float(np.mean(r[ok] / s[ok])) if ok.any() else np.nan


def expected_rs_iid(n: int) -> float:
    """Anis-Lloyd expected R/S for n independent observations, with S the population standard deviation.

    Peters (1994) multiplies this by (n - 1/2)/n; checked against simulation (``tests/test_quant.py``), the
    unadjusted formula is the accurate one for this definition of R/S, so the factor is left out.
    """
    if n <= 340:
        ratio = np.exp(lgamma((n - 1) / 2) - lgamma(n / 2)) / sqrt(pi)
    else:
        ratio = 1.0 / sqrt(n * pi / 2)
    i = np.arange(1, n)
    return float(ratio * np.sum(np.sqrt((n - i) / i)))


def sizes(length: int, smallest: int = 8) -> list[int]:
    """Block sizes: powers of two from ``smallest`` up to half the series."""
    out, n = [], smallest
    while n <= length // 2:
        out.append(n)
        n *= 2
    return out


def hurst(x, corrected: bool = True, smallest: int = 8) -> float:
    """Hurst exponent of a series of increments (e.g. daily log returns)."""
    x = np.asarray(x, float)
    ns = sizes(len(x), smallest)
    if len(ns) < 2:
        raise ValueError("series too short: need at least two block sizes")
    logn = np.log(ns)
    logrs = np.log([_rs(x, n) for n in ns])
    if corrected:
        return float(0.5 + np.polyfit(logn, logrs - np.log([expected_rs_iid(n) for n in ns]), 1)[0])
    return float(np.polyfit(logn, logrs, 1)[0])


def rolling(x, window: int, corrected: bool = True) -> np.ndarray:
    """Hurst over each trailing window; entry t uses x[t-window+1 .. t]. NaN until the first full window."""
    x = np.asarray(x, float)
    out = np.full(len(x), np.nan)
    for t in range(window - 1, len(x)):
        out[t] = hurst(x[t - window + 1: t + 1], corrected)
    return out
