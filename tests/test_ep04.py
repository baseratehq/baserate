"""Episode 4 checked on made-up prices with known answers."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

spec = importlib.util.spec_from_file_location("ep04", Path(__file__).resolve().parents[1] / "episodes/ep04_tqqq_200day/ep04.py")
ep04 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ep04)


def frame(o, c, start="2001-01-01"):
    return pd.DataFrame(dict(open=np.asarray(o, float), close=np.asarray(c, float)), index=pd.bdate_range(start, periods=len(c)))


def test_model_makes_three_times_the_day():
    b = frame([100, 102, 99], [100, 110, 99])                   # +10%, then -10%
    m = ep04.model_fund(b, pd.Series(0.0, index=b.index), 3, spread=0, fee=0)
    assert np.allclose(m["close"], [1, 1.3, 1.3 * .7]) and np.allclose(m["open"], [1, 1.06, 1.3 * (1 - 3 * .1)])


def test_model_pays_for_borrowing_and_fees():
    b = frame(np.full(253, 50.), np.full(253, 50.))
    m = ep04.model_fund(b, pd.Series(.05 / 252, index=b.index), 3, spread=.004, fee=.0095)
    assert m["close"].iloc[-1] / m["close"].iloc[0] == pytest.approx((1 - (2 * .054 + .0095) / 252) ** 252)


def test_one_times_with_no_costs_is_the_market():
    rng = np.random.default_rng(1)
    c = 100 * np.exp(np.cumsum(rng.normal(0, .01, 400)))
    b = frame(c * np.exp(rng.normal(0, .003, 400)), c)
    m = ep04.model_fund(b, pd.Series(1e-4, index=b.index), 1, spread=.004, fee=0)
    assert np.allclose(m["close"] / m["close"].iloc[0], c / c[0]) and np.allclose(m["open"] / m["close"], b["open"] / b["close"])


def test_splice_is_continuous_and_uses_the_real_fund_afterwards():
    m, r = frame([1, 1, 2, 3], [1, 2, 4, 8]), frame([9, 11, 12], [10, 15, 30], "2001-01-02")
    s = ep04.splice(m, r)
    assert list(s["close"]) == [5, 10, 15, 30] and list(s["open"].iloc[2:]) == [11, 12] and len(s) == 4


def test_fit_passes_itself_and_fails_a_drifting_model():
    rng = np.random.default_rng(2)
    c = np.exp(np.cumsum(rng.normal(0, .02, 1000)))
    r = frame(c, c)
    assert ep04.fit(r, r)["passes"] and ep04.fit(r, r)["gap"] == 0
    bad = frame(c, c * 1.02 ** (np.arange(1000) / 252))         # 2% a year too fast, almost perfectly correlated
    f = ep04.fit(bad, r)
    assert f["correlation"] > .999 and not f["passes"]


def test_ride_finds_the_worst_fall_and_the_longest_wait():
    ix = pd.date_range("2001-01-01", periods=6, freq="365D")
    r = ep04.ride(np.array([1., 2., .5, 1.5, 2.5, 2.]), ix)
    assert r["worst"] == -.75 and r["at_low"] == 5000 and r["peak_before"] == 20000 and r["low_date"] == str(ix[2].date())
    assert (r["wait_from"], r["wait_to"]) == (str(ix[1].date()), str(ix[4].date())) and r["recovered"]


def test_start_months_counts_wins():
    ix = pd.bdate_range("2001-01-01", "2007-12-31")
    up, flat = pd.Series(1.001 ** np.arange(len(ix)), index=ix), pd.Series(1.0, index=ix)
    m = ep04.start_months(dict(rule=up, sp500=flat, qqq=flat, tqqq=up * up, mix=flat))
    assert m["beats"] == dict(sp500=1.0, qqq=1.0, tqqq=0.0, mix=1.0) and m["lost_money"] == 0
    assert m["first"] == "2001-01-01" and m["last"] == "2002-12-02"
