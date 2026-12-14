"""baserate.framework.verdict — the three stamps, and the numbers behind each.

1. **Beats chance:** the strategy's after-cost total return is at or above the 95th percentile of its
   random-entry twins (one-sided 5%). The percentile is the share of twins *strictly below* the strategy, so a
   tie counts against it. A fail is reported as FAIL, never "inconclusive".
2. **Beats VOO:** strictly above the benchmark over the full window, in both halves, with costs doubled, and
   with every fill one bar late. All five must hold.
3. **Beats the real-world odds:** at or above the 97th percentile of the same twins (the top 3%). The 97% is
   tied to Chague, De-Losso & Giovannetti, "Day Trading for a Living?" (97% of day traders who persisted 300+
   days lost money). Because it is a stricter cut of the same distribution, stamp 3 implies stamp 1; it does not
   measure real traders' results directly.
"""
from __future__ import annotations

import numpy as np

CHANCE_PCT = 95.0
REAL_WORLD_PCT = 97.0
REAL_WORLD_SOURCE = "Chague, De-Losso & Giovannetti, Day Trading for a Living? https://ideas.repec.org/p/fgv/eesptd/525.html"


def percentile_among(strategy_return: float, twin_returns: np.ndarray) -> float:
    """Share of twins strictly below the strategy, in percent."""
    return float(100.0 * np.mean(np.asarray(twin_returns) < strategy_return))


def p_value(strategy_return: float, twin_returns: np.ndarray) -> float:
    """One-sided permutation p-value: (1 + twins at or above the strategy) / (N + 1)."""
    tw = np.asarray(twin_returns)
    return float((1 + np.sum(tw >= strategy_return)) / (len(tw) + 1))


def stamps(strategy_return: float, twin_returns: np.ndarray, voo_checks: list) -> dict:
    pct = percentile_among(strategy_return, twin_returns)
    return dict(
        beats_chance=dict(passed=pct >= CHANCE_PCT, percentile=pct, threshold=CHANCE_PCT,
                          p_value=p_value(strategy_return, twin_returns)),
        beats_voo=dict(passed=all(ch.passed for ch in voo_checks), checks=[ch.to_dict() for ch in voo_checks]),
        beats_real_world_odds=dict(passed=pct >= REAL_WORLD_PCT, percentile=pct, threshold=REAL_WORLD_PCT,
                                   source=REAL_WORLD_SOURCE,
                                   note="a stricter cut of the same twin distribution as stamp 1; it implies stamp 1"),
    )
