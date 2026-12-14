"""baserate.metrics — the performance statistics, defined once so every episode reports the same thing.

Two conventions worth stating because they are where most public backtests go wrong:

1. **Sharpe and alpha use the realised risk-free rate**, not a flat assumption. A constant Rf flatters
   or penalises whole eras depending on which constant you pick.
2. **Max drawdown is measured on the actual equity curve**, daily, not estimated from constituents. A
   weighted average of individual drawdowns is not a portfolio drawdown — positions don't bottom on the
   same day, so that estimate is always wrong and usually too pessimistic.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PPY = 252          # trading periods per year


def tstat(x) -> float:
    """t-statistic of the mean against zero. |t| > ~2 is the usual 'probably not noise' threshold."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 3:
        return float("nan")
    sd = x.std(ddof=1)
    return float(x.mean() / (sd / np.sqrt(len(x)))) if sd > 0 else float("nan")


def max_drawdown(equity: pd.Series) -> float:
    """Deepest peak-to-trough fall of the equity curve, as a negative fraction."""
    equity = pd.Series(equity).dropna()
    return float((equity / equity.cummax() - 1.0).min())


def summary(returns: pd.Series, rf: pd.Series | float = 0.0,
            benchmark: pd.Series | None = None) -> dict:
    """Full stat block for a daily return series.

    returns   — daily simple returns
    rf        — daily risk-free (Series aligned to `returns`, or a scalar)
    benchmark — daily simple returns of the benchmark; adds beta and Jensen's alpha when given
    """
    r = pd.Series(returns).dropna()
    if len(r) < 3:
        return {"n": len(r)}

    rf_s = pd.Series(rf, index=r.index) if np.isscalar(rf) else pd.Series(rf).reindex(r.index).ffill().fillna(0.0)
    ex = r - rf_s
    eq = (1.0 + r).cumprod()

    sd = r.std(ddof=1)
    ex_sd = ex.std(ddof=1)
    downside = ex[ex < 0].std(ddof=1)
    mdd = max_drawdown(eq)
    cagr = float(eq.iloc[-1] ** (PPY / len(r)) - 1.0)

    out = {
        "cagr": cagr,
        "vol": float(sd * np.sqrt(PPY)),
        "sharpe": float(ex.mean() / ex_sd * np.sqrt(PPY)) if ex_sd > 0 else float("nan"),
        "sortino": float(ex.mean() / downside * np.sqrt(PPY)) if downside and downside > 0 else float("nan"),
        "mdd": mdd,
        "calmar": float(cagr / abs(mdd)) if mdd < 0 else float("nan"),
        "n": len(r),
    }

    if benchmark is not None:
        b = pd.Series(benchmark).reindex(r.index).dropna()
        a = ex.reindex(b.index)
        exb = (b - rf_s.reindex(b.index)).dropna()
        a = a.reindex(exb.index).dropna()
        exb = exb.reindex(a.index)
        if len(a) > 2 and exb.var(ddof=1) > 0:
            beta = float(np.cov(a, exb, ddof=1)[0, 1] / exb.var(ddof=1))
            out["beta"] = beta
            out["alpha"] = float((a.mean() - beta * exb.mean()) * PPY)
    return out


HEADER = (f"{'':<26}{'CAGR':>9}{'VOL':>8}{'SHARPE':>8}{'SORTINO':>9}"
          f"{'MAXDD':>9}{'CALMAR':>8}{'BETA':>7}{'ALPHA':>9}")


def fmt(m: dict, label: str = "") -> str:
    """One formatted row matching HEADER."""
    def g(k):
        return m.get(k, float("nan"))
    row = (f"{label:<26}{g('cagr')*100:8.2f}%{g('vol')*100:7.2f}%{g('sharpe'):8.2f}"
           f"{g('sortino'):9.2f}{g('mdd')*100:8.2f}%{g('calmar'):8.2f}")
    if "beta" in m:
        row += f"{m['beta']:7.2f}{m['alpha']*100:8.2f}%"
    return row
