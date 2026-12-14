"""Tests for the statistics everything else depends on.

If these are wrong, every episode is wrong — so they are checked against closed-form answers rather
than against previous output.

    python -m pytest tests/ -q
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from baserate import execution, metrics


def test_cagr_exact():
    """A series that doubles over exactly one year of sessions must report 100%."""
    r = pd.Series([2 ** (1 / 252) - 1] * 252)
    assert metrics.summary(r)["cagr"] == pytest.approx(1.0, abs=1e-6)


def test_max_drawdown_known_path():
    eq = pd.Series([100, 120, 60, 90])          # peak 120 -> trough 60 = -50%
    assert metrics.max_drawdown(eq) == pytest.approx(-0.5)


def test_zero_vol_gives_no_sharpe():
    m = metrics.summary(pd.Series([0.0] * 100))
    assert np.isnan(m["sharpe"])


def test_beta_of_benchmark_against_itself_is_one():
    rng = np.random.default_rng(0)
    b = pd.Series(rng.normal(0, 0.01, 500))
    m = metrics.summary(b, rf=0.0, benchmark=b)
    assert m["beta"] == pytest.approx(1.0, abs=1e-9)
    assert m["alpha"] == pytest.approx(0.0, abs=1e-9)


def test_beta_scales_linearly():
    rng = np.random.default_rng(1)
    b = pd.Series(rng.normal(0, 0.01, 2000))
    m = metrics.summary(2.0 * b, rf=0.0, benchmark=b)
    assert m["beta"] == pytest.approx(2.0, abs=1e-9)


def test_tstat_matches_definition():
    x = np.array([1.0, 2.0, 3.0, 4.0])
    expected = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
    assert metrics.tstat(x) == pytest.approx(expected)


def test_sortino_ignores_upside_volatility():
    """Adding a huge winner must not reduce Sortino — that is the point of a downside-only measure."""
    base = pd.Series([0.01, -0.01] * 100)
    spiked = pd.concat([base, pd.Series([0.50])], ignore_index=True)
    assert metrics.summary(spiked)["sortino"] > metrics.summary(base)["sortino"]


def test_spread_buckets_are_monotonic_in_liquidity():
    """Less liquid must never be cheaper."""
    costs = [execution.half_spread_bps(v) for v in (500e6, 100e6, 20e6, 5e6, 1e6)]
    assert costs == sorted(costs)


def test_buy_fill_is_worse_than_close_and_sell_is_better():
    buy = execution.fill_price(100.0, "buy", dollar_volume=500e6)
    sell = execution.fill_price(100.0, "sell", dollar_volume=500e6)
    assert buy > 100.0 > sell


def test_impact_rises_with_participation():
    small = execution.slippage_bps(100.0, 500e6, daily_range=2.0, participation=0.01)
    large = execution.slippage_bps(100.0, 500e6, daily_range=2.0, participation=0.25)
    assert large > small


def test_fetch_one_missing_ticker(tmp_path, monkeypatch):
    """yfinance gives ticker-level columns for any list, even a list of one: fetching a single ticker must work."""
    import sys, types
    import numpy as np
    import pandas as pd
    from baserate import data

    idx = pd.date_range("2020-01-02", periods=3, freq="B")
    cols = pd.MultiIndex.from_product([["SPY"], ["Open", "High", "Low", "Close", "Volume"]])
    raw = pd.DataFrame(np.arange(15.0).reshape(3, 5) + 1, index=idx, columns=cols)
    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(download=lambda *a, **k: raw))
    monkeypatch.setattr(data, "CACHE_DIR", tmp_path)
    out = data.fetch(["SPY"], start="2020-01-01")
    assert list(out["SPY"].columns) == data.OHLC and len(out["SPY"]) == 3
    assert (tmp_path / "spy.csv").exists()
