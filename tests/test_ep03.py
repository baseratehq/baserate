"""Episode 3 checked on made-up prices with known answers."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from baserate.framework import hold

spec = importlib.util.spec_from_file_location("ep03", Path(__file__).resolve().parents[1] / "episodes/ep03_death_cross/ep03.py")
ep03 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ep03)


def series(x):
    return pd.Series(np.asarray(x, float), index=pd.bdate_range("2000-01-03", periods=len(x)))


def test_cross_is_the_first_close_below():
    c = series(np.r_[np.linspace(100, 200, 300), np.linspace(200, 100, 200)])
    st, x = ep03.above(c), ep03.crosses(ep03.above(c))
    f, s = c.rolling(50).mean(), c.rolling(200).mean()
    assert len(x) == 1 and f.iloc[x[0]] < s.iloc[x[0]] and f.iloc[x[0] - 1] >= s.iloc[x[0] - 1]
    assert st.iloc[:199].isna().all() and st.iloc[199] == 1


def test_signal_never_uses_later_prices():
    rng = np.random.default_rng(1)
    c = series(100 * np.exp(np.cumsum(rng.normal(0, .01, 900))))
    d = c.copy()
    d.iloc[600:] *= 3
    assert ep03.above(c).iloc[:600].equals(ep03.above(d).iloc[:600])


def test_worst_ahead_excludes_today_and_needs_a_full_window():
    a = ep03.worst_ahead(np.array([10., 8, 9, 5, 20]), 2)
    assert np.allclose(a[:3], [-.2, 5 / 8 - 1, 5 / 9 - 1]) and np.isnan(a[3:]).all()


def test_bears_both_conventions():
    c = np.array([100., 110, 87, 70, 90, 60, 80, 120, 95, 130])
    assert ep03.bears(c) == [(1, 2, 3), (4, 5, 5), (7, 8, 8)]
    assert ep03.bears(c, to_new_high=True) == [(1, 2, 5), (7, 8, 8)]


def test_rule_trades_the_bar_after_the_signal():
    c = series([10., 10, 10, 5, 5, 10])
    b = pd.DataFrame(dict(open=c, close=c))
    st = pd.Series([1., 1, 0, 0, 1, 1], index=c.index)          # known at the close of bar 2: out at bar 3's open
    r = ep03.sell_rule(b, st, pd.Series(0., index=c.index), n=20)
    # out from bar 3's open (which is already 5): the drop is taken, and it's back in at bar 5's open, after the rise
    assert r["rule"]["total"] == pytest.approx(.5 * (1 - ep03.COST) ** 3 - 1)


def test_steady_mix_all_in_is_buy_and_hold():
    rng = np.random.default_rng(2)
    c = 100 * np.exp(np.cumsum(rng.normal(0, .01, 300)))
    o = c * np.exp(rng.normal(0, .003, 300))
    legs, ix = hold.Legs(o, c, np.full(300, 1e-4)), pd.bdate_range("2001-01-01", periods=300)
    assert ep03.steady_mix(legs, ix, 1.0, 0.0)[-1] == pytest.approx(hold.run(legs, np.ones(300), 0.0).equity[-1])
