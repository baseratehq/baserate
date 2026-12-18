"""Shannon entropy (Shannon, 1948): H = −Σ p · log2(p), in bits.

For a price series we measure the entropy of the *pattern* of up and down days: each run of ``word`` days
(default 3) is one of 2^word up/down patterns, and H is the entropy of how often each pattern appears in a window.
Maximum is ``word`` bits (every pattern equally common: no structure); lower means some patterns dominate.
"""
from __future__ import annotations

import numpy as np


def shannon(p) -> float:
    p = np.asarray(p, float)
    p = p[p > 0] / p[p > 0].sum()
    return float(-(p * np.log2(p)).sum()) if len(p) else 0.0


def pattern_codes(returns, word: int = 3) -> np.ndarray:
    """Code of the up/down pattern ending at each day (−1 until ``word`` days exist). A zero return counts as down."""
    up = (np.asarray(returns, float) > 0).astype(int)
    codes = np.full(len(up), -1)
    for t in range(word - 1, len(up)):
        codes[t] = int("".join(map(str, up[t - word + 1: t + 1])), 2)
    return codes


def rolling(returns, window: int, word: int = 3) -> np.ndarray:
    """Entropy of the patterns in each trailing window of ``window`` days (NaN until it is full)."""
    codes = pattern_codes(returns, word)
    out = np.full(len(codes), np.nan)
    for t in range(window + word - 2, len(codes)):
        c = codes[t - window + 1: t + 1]
        out[t] = shannon(np.bincount(c[c >= 0], minlength=2 ** word))
    return out
