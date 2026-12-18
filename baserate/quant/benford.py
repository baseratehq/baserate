"""Benford's law (Newcomb, 1881; Benford, 1938): in many naturally occurring numbers, the first digit d appears
with probability log10(1 + 1/d), so 1 leads about 30% of the time and 9 under 5%.

Forensic accountants (Nigrini) test conformity by the mean absolute deviation (MAD) between observed and expected
first-digit shares. Nigrini's first-digit bands: close conformity below 0.006, acceptable to 0.012, marginal to
0.015, nonconformity above. Conformity says nothing about where a price goes next.
"""
from __future__ import annotations

import numpy as np

EXPECTED = np.log10(1 + 1 / np.arange(1, 10))
BANDS = ((0.006, "close conformity"), (0.012, "acceptable conformity"), (0.015, "marginally acceptable"),
         (np.inf, "nonconformity"))


def first_digits(x) -> np.ndarray:
    x = np.abs(np.asarray(x, float))
    x = x[np.isfinite(x) & (x > 0)]
    return (x / 10 ** np.floor(np.log10(x))).astype(int)


def test(x) -> dict:
    d = first_digits(x)
    obs = np.bincount(d, minlength=10)[1:10] / len(d)
    mad = float(np.mean(np.abs(obs - EXPECTED)))
    verdict = next(label for limit, label in BANDS if mad <= limit)
    return dict(n=int(len(d)), observed=obs.tolist(), expected=EXPECTED.tolist(), mad=mad, verdict=verdict)
