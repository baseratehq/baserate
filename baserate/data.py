"""baserate.data — free, keyless market data with an on-disk cache.

Every number in a BaseRateHQ video comes from data anyone can download without an account, a key, or a
subscription. That is deliberate: a result you cannot reproduce is a claim, not a finding.

Prices come from Yahoo (via `yfinance`) with `auto_adjust=True`, so the OHLC series are adjusted for
both splits and dividends — i.e. **total return**. The risk-free rate is the 3-month Treasury (DGS3MO)
straight off FRED's public CSV endpoint.

Everything is cached to `data/` on first download. Re-runs are offline and deterministic, which means
your numbers can't quietly drift because a vendor revised a price between runs. Delete the cache or
pass `refresh=True` to re-pull.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

CACHE_DIR = Path(__file__).resolve().parents[1] / "data"
DEFAULT_START = "1993-01-01"          # SPY's inception year; ample for any window we use
HISTORY_START = {"^GSPC": "1927-12-30", "^NDX": "1985-10-01"}   # series that go back further than that, and need to
FALLBACK_RF = 0.02                    # annual, used only if FRED is unreachable (documented in output)

OHLC = ["open", "high", "low", "close", "volume"]


def _cache_path(ticker: str) -> Path:
    return CACHE_DIR / f"{ticker.replace('^', '_').lower()}.csv"


def fetch(tickers: Iterable[str], start: str = DEFAULT_START, end: str | None = None,
          refresh: bool = False) -> dict[str, pd.DataFrame]:
    """Daily split- and dividend-adjusted OHLCV per ticker, indexed by date.

    Returns a dict of {ticker: DataFrame[open, high, low, close, volume]}. Cached per ticker as CSV.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tickers = list(tickers)
    out: dict[str, pd.DataFrame] = {}
    missing = []

    for t in tickers:
        p = _cache_path(t)
        if p.exists() and not refresh:
            df = pd.read_csv(p, index_col=0, parse_dates=True)
            out[t] = df
        else:
            missing.append(t)

    if missing:
        import yfinance as yf                      # imported lazily so cached runs need no network stack
        # ALWAYS cache full history regardless of the window asked for, then slice on return. If the
        # cache were start-dependent, whichever caller ran first would silently cap every later one.
        # yfinance also treats `end` as EXCLUSIVE, so ask for one day past what the caller wants —
        # without that the final session is dropped from every result.
        # Tickers in HISTORY_START are pulled separately, from their own first day.
        groups = [[t for t in missing if t not in HISTORY_START]] + [[t] for t in missing if t in HISTORY_START]
        raws = {}
        for g in filter(None, groups):
            raw = yf.download(g, start=HISTORY_START.get(g[0], DEFAULT_START), end=None, auto_adjust=True,
                              progress=False, group_by="ticker", threads=False)
            raws.update({t: raw for t in g})
        for t in missing:
            raw = raws[t]
            # yfinance returns ticker-level columns whenever it is given a list, even a list of one
            df = (raw[t] if isinstance(raw.columns, pd.MultiIndex) else raw).dropna(how="all")
            df = df.rename(columns=str.lower)[OHLC].dropna()
            df.index.name = "date"
            df.to_csv(_cache_path(t))
            out[t] = df

    if end:
        out = {t: df.loc[:end] for t, df in out.items()}
    return {t: df.loc[start:] for t, df in out.items()}


def risk_free_daily(index: pd.DatetimeIndex, refresh: bool = False) -> pd.Series:
    """Realised daily risk-free rate aligned to `index`, from FRED's 3-month Treasury (DGS3MO).

    Using the realised short rate rather than a flat assumption matters: rates were near zero for much
    of 2009-2021 and near 5% in 2023-2024, and a constant would misprice Sharpe and alpha in both eras.
    Falls back to a documented constant if FRED is unreachable.
    """
    p = CACHE_DIR / "dgs3mo.csv"
    if not p.exists() or refresh:
        try:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO"
            pd.read_csv(url).to_csv(p, index=False)
        except Exception as exc:                    # offline / FRED down — say so, don't fail silently
            print(f"  [warn] FRED unreachable ({exc}); using flat {FALLBACK_RF:.1%} risk-free")
            return pd.Series(FALLBACK_RF / 252.0, index=index)

    df = pd.read_csv(p)
    df.columns = ["date", "rate"]
    s = (pd.to_numeric(df["rate"], errors="coerce")
           .set_axis(pd.to_datetime(df["date"]))
           .dropna())
    return (s.reindex(index.union(s.index)).ffill().reindex(index).ffill().bfill()) / 100.0 / 252.0


def trading_days(df: pd.DataFrame) -> int:
    return len(df)
