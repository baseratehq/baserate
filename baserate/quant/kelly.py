"""The Kelly criterion (Kelly, 1956): the bet size that maximises long-run growth.

For a bet won with probability p that pays b per unit risked (and loses the unit otherwise):

    f* = (p · b − q) / b,   q = 1 − p          growth per bet: g(f) = p · ln(1 + f · b) + q · ln(1 − f)

f* ≤ 0 means don't bet. Kelly is only as good as p and b: size with an overestimated edge and growth falls, and
at about twice the right fraction it is gone.
"""
from __future__ import annotations

import numpy as np


def fraction(p: float, b: float = 1.0) -> float:
    return float((p * b - (1 - p)) / b)


def growth(f: float, p: float, b: float = 1.0) -> float:
    """Expected log growth per bet when betting fraction f of the account."""
    if f >= 1:
        return float("-inf")
    return float(p * np.log1p(f * b) + (1 - p) * np.log1p(-f))


def bets_to_lose(share: float, f: float, p: float, b: float = 1.0) -> float:
    """Bets until a fraction ``share`` of the account is gone on average (at negative growth), else inf."""
    g = growth(f, p, b)
    return float(np.log(1 - share) / g) if g < 0 else float("inf")
