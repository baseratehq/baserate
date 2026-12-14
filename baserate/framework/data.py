"""baserate.framework.data — bars plus the indicators the engine needs, aligned so nothing peeks ahead.

``MarketData`` is a plain container of numpy arrays over one instrument's test window. Every per-bar input the
engine uses on bar *t* is shifted so that it was knowable **before the open of t**: ATR through the prior close,
the prior bar's range and dollar volume for the cost model, and the prior day's cash yield.

Indicators are computed on the **full cached history** and then sliced to the window (the same rule
``baserate.data`` follows for its cache), so a later start date never changes an earlier bar's ATR. An episode that must reproduce an older
script exactly can pass ``warmup_start`` to seed the indicators from the same date that script used.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .. import execution
from .sources import fred, yahoo


@dataclass
class MarketData:
    ticker: str
    index: pd.DatetimeIndex
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    atr: np.ndarray            # ATR through the prior close
    cash: np.ndarray           # daily simple yield earned on a flat bar (prior day's quote)
    adv: np.ndarray            # 20-bar average dollar volume through the prior close
    prev_range: np.ndarray     # prior bar's high - low, as a fraction of its close
    meta: dict = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.index)

    def half_spread_bps(self) -> np.ndarray:
        return np.array([execution.half_spread_bps(v) for v in self.adv])


def wilder_atr(bars: pd.DataFrame, n: int) -> pd.Series:
    """Wilder ATR (EWM, alpha = 1/n) of the true range, NOT shifted."""
    h, l, c = bars["high"], bars["low"], bars["close"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def build(bars: pd.DataFrame, ticker: str, start: str, end: str | None = None, atr_len: int = 14,
          cash: pd.Series | None = None, warmup_start: str | None = None, meta: dict | None = None) -> MarketData:
    """Assemble a MarketData window from daily OHLCV bars (lower-case columns) and an optional daily cash
    yield series (simple daily rate, indexed by date, NOT yet shifted)."""
    full = bars if warmup_start is None else bars.loc[warmup_start:]
    atr = wilder_atr(full, atr_len).shift(1)
    dollar_vol = (full["close"] * full["volume"]).rolling(20, min_periods=1).mean().shift(1)
    prev_range = ((full["high"] - full["low"]) / full["close"]).shift(1)
    if cash is None:
        cash_s = pd.Series(0.0, index=full.index)
    else:
        cash_s = cash.reindex(full.index).ffill().shift(1).fillna(0.0)
    win = slice(start, end)
    df = pd.DataFrame({"o": full["open"], "h": full["high"], "l": full["low"], "c": full["close"],
                       "atr": atr, "cash": cash_s, "adv": dollar_vol, "rng": prev_range}).loc[win]
    if df["atr"].isna().any():
        raise ValueError(f"ATR({atr_len}) undefined at the start of the window; start later or warm up earlier")
    f = lambda k: df[k].to_numpy(float)
    return MarketData(ticker=ticker, index=df.index, o=f("o"), h=f("h"), l=f("l"), c=f("c"), atr=f("atr"),
                      cash=f("cash"), adv=f("adv"), prev_range=f("rng").copy(), meta=dict(meta or {}))


def load(ticker: str, start: str, end: str | None = None, atr_len: int = 14, cash: str = "DGS3MO",
         refresh: bool = False) -> MarketData:
    """Free-data MarketData for one ticker: Yahoo daily bars and the chosen cash series."""
    bars = yahoo.daily(ticker, refresh=refresh)
    if cash == "DGS3MO":
        cash_s, cash_src = fred.dgs3mo_daily(bars.index, refresh=refresh), "FRED DGS3MO"
    elif cash == "IRX":
        cash_s, cash_src = yahoo.irx_daily(refresh=refresh), "Yahoo ^IRX"
    elif cash == "none":
        cash_s, cash_src = None, "none"
    else:
        raise ValueError(f"unknown cash series {cash!r}")
    return build(bars, ticker, start, end, atr_len, cash_s,
                 meta=dict(source="Yahoo (yfinance, auto_adjust=True)", cash=cash_src))
