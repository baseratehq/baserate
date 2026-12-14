"""Shared fixtures: synthetic markets, so the framework's behaviour is tested without downloading anything."""
import numpy as np
import pandas as pd
import pytest

from baserate.framework.data import MarketData, build


def synthetic_bars(n=300, seed=0, drift=0.0003, vol=0.012, start="2020-01-01"):
    """Daily OHLCV from a geometric random walk with small opening gaps. Not market data."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, periods=n)
    c = 100 * np.exp(np.cumsum(drift + vol * rng.standard_normal(n)))
    o = np.r_[100.0, c[:-1]] * np.exp(0.003 * rng.standard_normal(n))
    hi = np.maximum(o, c) * (1 + np.abs(0.006 * rng.standard_normal(n)))
    lo = np.minimum(o, c) * (1 - np.abs(0.006 * rng.standard_normal(n)))
    return pd.DataFrame({"open": o, "high": hi, "low": lo, "close": c, "volume": 1e8}, index=idx)


def synthetic_md(n=300, seed=0, **kw):
    bars = synthetic_bars(n + 20, seed, **kw)
    return build(bars, "SYN", str(bars.index[20].date()), atr_len=14)


def hand_md(o, h, l, c, atr=1.0, cash=0.0):
    """MarketData from explicit bar arrays, for fill-rule tests."""
    o, h, l, c = (np.asarray(x, float) for x in (o, h, l, c))
    n = len(o)
    return MarketData(ticker="HAND", index=pd.bdate_range("2021-01-04", periods=n), o=o, h=h, l=l, c=c,
                      atr=np.full(n, float(atr)), cash=np.full(n, float(cash)), adv=np.full(n, 1e10),
                      prev_range=np.full(n, 0.01))


@pytest.fixture
def md():
    return synthetic_md()
