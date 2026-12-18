"""Episode 1's rules: no look-ahead, and hand-checkable behaviour."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "episodes" / "ep01_quant_equations"))
import ep01_rules as rules  # noqa: E402

from baserate.framework.strategy import check_no_lookahead  # noqa: E402
from conftest import synthetic_md  # noqa: E402


class Wrap:
    """Adapts a rule (closes -> positions) to the framework's look-ahead check."""

    def __init__(self, name, fn):
        self.name, self.fn = name, fn

    def signals(self, md):
        t = np.asarray(self.fn(md).target, float)
        return pd.Series(t if t.ndim == 1 else t[:, 0], index=md.index)


RULES = [
    ("kalman", lambda md: rules.kalman_trend(md.c, 0.01, warmup=20)),
    ("ema", lambda md: rules.ema_trend(md.c, 0.01, warmup=20)),
    ("hurst", lambda md: rules.hurst_regime(md.c, 64, 0.03)),
    ("entropy", lambda md: rules.low_entropy(md.c, 30, 50, history=60)),
    ("hawkes", lambda md: rules.hawkes_calm(md.c, md.index, 2.0, shock=-0.01, first_fit_year=md.index[0].year)),
]


@pytest.mark.parametrize("name,fn", RULES)
def test_no_lookahead(name, fn):
    md = synthetic_md(n=900, seed=4)
    check_no_lookahead(Wrap(name, fn), md, points=(0.4, 0.6, 0.8))


def _ou_pair_prices(n, seed, b_coef=0.93):
    """Two prices whose log spread is an AR(1) with a half-life of about 10 days."""
    rng = np.random.default_rng(seed)
    b = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    s = np.zeros(n)
    for t in range(1, n):
        s[t] = b_coef * s[t - 1] + rng.normal(0, 0.01)
    return b * np.exp(s), b, rng


def test_pairs_rule_has_no_lookahead():
    n = 700
    a, b, rng = _ou_pair_prices(n, 8)
    base = rules.ou_pair(a, b, lookback=126, entry=1.5).target
    assert np.abs(base).sum() > 0                       # it trades on this series
    for cut in (300, 450, 600):
        a2, b2 = a.copy(), b.copy()
        a2[cut:] *= rng.uniform(0.8, 1.2, n - cut); b2[cut:] *= rng.uniform(0.8, 1.2, n - cut)
        moved = rules.ou_pair(a2, b2, lookback=126, entry=1.5).target
        assert np.array_equal(moved[: cut + 1], base[: cut + 1])


def test_pairs_legs_are_half_and_opposite():
    a, b, _ = _ou_pair_prices(600, 9)
    t = rules.ou_pair(a, b, lookback=126, entry=1.5).target
    on = np.abs(t[:, 0]) > 0
    assert on.any() and np.allclose(t[on, 0], -t[on, 1]) and np.allclose(np.abs(t[on, 0]), 0.5)


def test_kalman_rule_is_long_above_the_filter_from_the_next_bar():
    c = np.r_[np.full(80, 100.0), np.full(20, 120.0)]          # a step up at bar 80
    s = rules.kalman_trend(c, 0.01, warmup=60)
    assert s.target[80] == 0 and s.target[81] == 1             # decided at the close of 80, held from bar 81


def test_filtered_rule_is_in_only_when_both_are():
    a = rules.Signal(np.array([1, 1, 0, 1.0]), 0)
    b = rules.Signal(np.array([1, 0, 1, 1.0]), 1)
    f = rules.filtered(a, b)
    assert f.target.tolist() == [1, 0, 0, 1] and f.first_valid == 1


def test_pairs_rule_skips_spreads_that_revert_too_fast_or_never():
    rng = np.random.default_rng(10)
    b = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 600)))
    noise = b * np.exp(rng.normal(0, 0.02, 600))                       # half-life under a day
    walk = b * np.exp(np.cumsum(rng.normal(0, 0.01, 600)))             # never reverts
    assert np.abs(rules.ou_pair(noise, b, lookback=126).target).sum() == 0
    assert np.abs(rules.ou_pair(walk, b, lookback=126).target).sum() < np.abs(
        rules.ou_pair(*_ou_pair_prices(600, 11)[:2], lookback=126).target).sum()


def test_kelly_sizing_before_enough_spells_is_the_unsized_rule():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "episodes" / "ep01_quant_equations"))
    import ep01
    from baserate.framework import hold
    rng = np.random.default_rng(12)
    p = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, 800)))
    legs = hold.Legs(o=p * np.exp(rng.normal(0, 0.002, 800)), c=p, cash=np.full(800, 0.0001))
    tgt = np.repeat(rng.random(80) < 0.5, 10).astype(float)
    k = ep01.kelly_sizing(tgt, legs, min_spells=10_000)
    for lam in ("1 Kelly", "0.5 Kelly", "0.25 Kelly"):
        assert k[lam]["total_return"] == pytest.approx(k["unsized"]["total_return"])
