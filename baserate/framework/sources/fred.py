"""FRED's public CSV: the 3-month Treasury (DGS3MO) as a simple daily rate, and any other series as published."""
from __future__ import annotations

import pandas as pd

from ... import data as _data


def dgs3mo_daily(index: pd.DatetimeIndex, refresh: bool = False) -> pd.Series:
    return _data.risk_free_daily(index, refresh=refresh)


def series(series_id: str, refresh: bool = False) -> pd.Series:
    """A FRED series in its own units, cached like the prices. Raises if FRED can't be reached: no silent fallback."""
    p = _data.CACHE_DIR / f"fred_{series_id.lower()}.csv"
    if not p.exists() or refresh:
        _data.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}").to_csv(p, index=False)
    df = pd.read_csv(p)
    df.columns = ["date", "value"]
    return pd.to_numeric(df["value"], errors="coerce").set_axis(pd.to_datetime(df["date"])).dropna()
