"""Buying plans (all at once, in parts, on a dip), checked against values worked by hand."""
import numpy as np
import pandas as pd
import pytest

from baserate.framework import plans

C = 0.0002


def market(o, c=None, cash=0.0, start="2020-01-01"):
    idx = pd.bdate_range(start, periods=len(o))
    return plans.Market(idx, o, o if c is None else c, np.full(len(o), cash))


def one(i, buys, e):
    return plans.Starts(np.array([i]), np.array([buys]), np.array([e]))


def walk(n, seed=0, cash=0.0001):
    r = np.random.default_rng(seed)
    p = 100 * np.exp(np.cumsum(r.normal(0.0003, 0.011, 2 * n)))
    return market(p[::2], p[1::2], cash)


def test_month_starts_use_first_trading_days_and_whole_plans_only():
    m = market(np.ones(260))
    s = plans.month_starts(m.index, 3)
    assert [str(m.index[b].date()) for b in s.monthly[0]] == ["2020-01-01", "2020-02-03", "2020-03-02"]
    assert str(m.index[s.e[0]].date()) == "2020-04-01"
    assert s.e[-1] < len(m.index) and m.index[s.e[-1]].month == m.index[-1].month
    assert plans.month_starts(m.index, 3, first="2020-02").i[0] == s.i[1]


def test_lump_sum_pays_one_side_once():
    assert plans.lump(market([100, 110, 121]), one(0, [0], 2), C)[0] == pytest.approx((1 - C) * 1.21)


def test_two_parts_by_hand_with_interest_going_in_last():
    m = market([100, 50, 80], cash=0.01)
    # half buys 0.5/100 shares; the other half grows 1% and buys at 50
    want = (1 - C) * (0.5 * 80 / 100 + 0.5 * 1.01 * 80 / 50)
    assert plans.dca(m, one(0, [0, 1], 2), C)[0] == pytest.approx(want)


def test_dca_in_a_flat_market_equals_cash_interest_on_the_waiting_part():
    m = market(np.full(5, 100.0), cash=0.001)
    got = plans.dca(m, one(0, [0, 2], 4), 0.0)[0]
    assert got == pytest.approx(0.5 + 0.5 * 1.001 ** 2)


def test_parts_in_random_months_average_out_to_dca():
    """Why DCA can't pass or fail "beats chance": each part's result depends only on its own month."""
    m = walk(300, 3, cash=0.0)
    s = plans.month_starts(m.index, 12)
    per_month = (1 - C) * m.o[s.e][:, None] / m.o[s.monthly]
    assert plans.dca(m, s, C) == pytest.approx(per_month.mean(axis=1))


def test_steady_mix_by_hand():
    m = market([100, 200, 100], cash=0.0)
    s = plans.Starts(np.array([0]), np.array([[0, 1]]), np.array([2]))
    v = (1 - .5 * C) * 1.5                       # half doubles
    v *= 1 - (2 / 3 - .5) * C                    # sold back from two thirds to a half
    assert plans.steady_mix(m, s, C, 0.5)[0] == pytest.approx(v * 0.75)


def test_steady_mix_at_the_ends_is_lump_sum_and_cash():
    m = walk(300, 1)
    s = plans.month_starts(m.index, 6)
    assert plans.steady_mix(m, s, C, 1.0) == pytest.approx(plans.lump(m, s, C))
    assert plans.steady_mix(m, s, C, 0.0) == pytest.approx(plans.stay_in_cash(m, s))


def test_dca_is_riskier_than_a_steady_mix_of_the_same_average_share():
    """Independent months: spread should be sqrt(mean(w^2)) / mean(w) = 1.132 times the steady mix's, same average."""
    r = np.random.default_rng(5)
    x = r.normal(0.0, 0.02, (200_000, 12))
    w = np.arange(1, 13) / 12
    assert w.mean() == pytest.approx(plans.average_share(12))
    ratio = (x @ w).std() / (x.sum(axis=1) * w.mean()).std()
    assert ratio == pytest.approx(1.132, abs=0.01)


def test_dip_buys_at_the_open_after_the_close_that_triggers():
    c = [100, 100, 95, 89, 90, 99]
    m = market([100, 100, 100, 94, 88, 90], c)
    assert plans.dip_waits(m, one(0, [0], 5), 0.10)[0] == 4      # close of bar 3 is 11% down: buy at bar 4
    assert plans.dip_waits(m, one(4, [4], 5), 0.10)[0] == 0      # already down at the prior close: buy on day one
    assert plans.dip_waits(m, one(0, [0], 5), 0.20)[0] == -1     # never: deadline
    assert plans.dip_waits(m, one(0, [0], 4), 0.10)[0] == -1     # the trigger lands on the deadline itself


def test_dip_signal_never_uses_the_close_of_its_own_purchase_day_or_later():
    m = walk(600, 7)
    s = plans.month_starts(m.index, 6)
    w = plans.dip_waits(m, s, 0.05)
    j = int(np.flatnonzero(w > 5)[0])
    buy = s.i[j] + w[j]
    c = m.c.copy()
    c[buy:] = c[buy:] * np.random.default_rng(1).uniform(0.3, 3, len(c) - buy)
    assert plans.dip_waits(plans.Market(m.index, m.o, c, m.cash), s, 0.05)[j] == w[j]


def test_buy_after_values():
    m = market([100, 80, 120], cash=0.01)
    s = one(0, [0], 2)
    assert plans.buy_after(m, s, np.array([0]), C)[0] == pytest.approx(plans.lump(m, s, C)[0])
    assert plans.buy_after(m, s, np.array([1]), C)[0] == pytest.approx((1 - C) * 1.01 * 120 / 80)
    assert plans.buy_after(m, s, np.array([-1]), C)[0] == pytest.approx((1 - C) * 1.01 ** 2)
    assert plans.buy_after(m, s, np.array([1]), C, late=1)[0] == pytest.approx((1 - C) * 1.01 ** 2)


def test_block_shuffle_keeps_every_wait_and_most_neighbours():
    r = np.random.default_rng(0)
    p = [plans.shuffle_blocks(395, 24, r) for _ in range(200)]
    assert all(np.array_equal(np.sort(q), np.arange(395)) for q in p)
    broken = np.mean([(np.diff(q) % 395 != 1).mean() for q in p])
    assert broken == pytest.approx(1 / 24, abs=0.01)
    assert len({q[0] for q in p}) > 100


def test_twins_of_a_constant_wait_are_all_the_same():
    m = walk(600, 2)
    s = plans.month_starts(m.index, 6)
    t = plans.dip_twins(m, s, np.full(len(s.i), 10), C, n=50, seed=1)
    assert t == pytest.approx(np.full(50, plans.buy_after(m, s, np.full(len(s.i), 10), C).mean()))


def test_worst_drop_by_hand():
    m = market([100, 100, 50, 60], [100, 50, 60, 60])
    s = one(0, [0], 3)
    assert plans.worst_drops(m, s, [np.array([0])], 0.0)[0] == pytest.approx(-0.5)
    # half in at 100, half at 50: 1.0, then 0.25 + 0.5, then 0.3 + 0.6
    assert plans.worst_drops(m, s, [np.array([0, 2])], 0.0)[0] == pytest.approx(-0.25)
    assert plans.worst_drops(m, s, [np.array([3])], 0.0)[0] == 0.0        # waited to the deadline: never exposed


def test_worst_drop_path_ends_where_the_ending_value_says():
    m = walk(400, 9)
    s = plans.month_starts(m.index, 6)
    flat = plans.Market(m.index, m.o, m.o, m.cash)
    assert (plans.worst_drops(flat, s, plans.dca_bars(s), C) <= 0).all()
    assert (plans.worst_drops(m, s, [np.array([i]) for i in s.i], C)
            <= plans.worst_drops(m, s, plans.dca_bars(s), C) + 1e-9).mean() > 0.7


def test_bootstrap_range_is_wider_for_clustered_data():
    r = np.random.default_rng(4)
    iid = r.normal(size=400)
    clustered = np.repeat(r.normal(size=20), 20)
    a, b = plans.bootstrap_ranges(iid, 2000, 1), plans.bootstrap_ranges(clustered, 2000, 1)
    assert a[0] < iid.mean() < a[1] and b[1] - b[0] > 2 * (a[1] - a[0])


def test_scramble_keeps_the_days_and_the_total():
    m = walk(500, 11)
    x = plans.scramble(m, np.random.default_rng(2))
    assert np.sort(x.c / x.o) == pytest.approx(np.sort(m.c / m.o))
    assert x.c[-1] == pytest.approx(m.c[-1]) and not np.allclose(x.c, m.c)


def test_timing_skill_is_zero_for_a_constant_wait_and_matches_brute_force():
    m = walk(600, 12)
    s = plans.month_starts(m.index, 6)
    assert plans.timing_skill(m, s, np.full(len(s.i), 7), C) == pytest.approx(0)
    w = plans.dip_waits(m, s, 0.05)
    pairs = np.mean([plans.buy_after(m, s, np.full(len(s.i), x), C).mean() for x in w])
    assert plans.timing_skill(m, s, w, C) == pytest.approx(plans.buy_after(m, s, w, C).mean() - pairs)


def test_scrambled_markets_catch_a_planted_dip_effect():
    """Prices that always bounce after a 5% dip: the dip rule must land at the top of its scrambled twins."""
    r = np.random.default_rng(8)
    p, high, boost = [100.0], 100.0, 0
    for z in r.normal(0, 0.01, 2500):
        boost = 40 if p[-1] <= 0.95 * high else max(0, boost - 1)
        p.append(p[-1] * (1 + z + (0.004 if boost else -0.0005)))
        high = max(p[-252:])
    m = market(np.array(p[:-1]), np.array(p[1:]))
    s = plans.month_starts(m.index, 12)
    null = plans.scrambled_skill(m, s, (0.05,), C, n=100, seed=1)[:, 0]
    assert np.mean(null < plans.timing_skill(m, s, plans.dip_waits(m, s, 0.05), C)) >= 0.95
