"""Signal-held positions and spell-shuffle twins, checked against returns worked by hand."""
import numpy as np
import pytest

from baserate.framework import hold, verdict

C = 0.0002          # 2 bps a side


def legs(o, c, cash=None):
    o, c = np.asarray(o, float), np.asarray(c, float)
    return hold.Legs(o=o, c=c, cash=np.zeros(len(o)) if cash is None else np.asarray(cash, float))


O = [100, 102, 101, 105, 104]
CL = [101, 103, 100, 106, 103]


def test_always_long_is_buy_and_hold_less_one_entry_cost():
    r = hold.run(legs(O, CL), np.ones(5), C)
    assert r.total_return == pytest.approx((1 - C) * CL[-1] / O[0] - 1)
    assert r.trades == 1 and r.exposure == 1.0


def test_always_flat_earns_the_cash_yield():
    cash = [0.0001, 0.0002, 0.0, 0.0001, 0.0003]
    r = hold.run(legs(O, CL, cash), np.zeros(5), C)
    assert r.total_return == pytest.approx(np.prod(1 + np.array(cash)) - 1)
    assert r.trades == 0


def test_one_day_long_enters_at_the_open_and_exits_at_the_next_open():
    r = hold.run(legs(O, CL), [0, 0, 1, 0, 0], C)
    assert r.total_return == pytest.approx((1 - C) * (CL[2] / O[2]) * (O[3] / CL[2]) * (1 - C) - 1)


def test_one_day_short_mirrors_the_long():
    r = hold.run(legs(O, CL), [0, 0, -1, 0, 0], C)
    session, gap = CL[2] / O[2] - 1, O[3] / CL[2] - 1
    assert r.total_return == pytest.approx((1 - C) * (1 - session) * (1 - gap) * (1 - C) - 1)


def test_a_flip_pays_two_sides():
    r = hold.run(legs([100] * 4, [100] * 4), [0, 1, -1, 0], C)
    assert r.total_return == pytest.approx((1 - C) * (1 - 2 * C) * (1 - C) - 1)
    assert r.trades == 2


def test_late_fills_shift_the_position_by_one_bar():
    a = hold.run(legs(O, CL), [0, 1, 1, 0, 0], C, late=True)
    b = hold.run(legs(O, CL), [0, 0, 1, 1, 0], C)
    assert a.total_return == pytest.approx(b.total_return)


def test_half_position_earns_cash_on_the_other_half():
    cash = [0.001] * 5
    r = hold.run(legs([100] * 5, [100] * 5, cash), [0.5] * 5, 0.0)
    assert r.total_return == pytest.approx(1.0005 ** 5 - 1)


def test_pairs_on_identical_legs_only_pay_costs():
    p = np.array([100, 103, 99, 104.0])
    two = hold.Legs(o=np.c_[p, p], c=np.c_[p * 1.01, p * 1.01], cash=np.zeros(4))
    r = hold.run(two, np.array([[0, 0], [0.5, -0.5], [0.5, -0.5], [0, 0]]), C)
    assert r.total_return == pytest.approx((1 - C) * (1 - C) - 1)


def test_shuffle_keeps_every_spell_and_the_warm_up():
    """Here every in-market spell is separated by a flat one, so no two can merge: the twin must hold exactly the
    same (side, length) spells, in some order, and leave the warm-up bars alone."""
    rng = np.random.default_rng(3)
    st = np.array([0, 0, 0, 1, 1, 0, -1, -1, -1, 0, 0, 1, 0, 1, 1, 1, 0], np.int8)
    spells = lambda s: sorted(zip(hold._spells(s)[2].tolist(), hold._spells(s)[1].tolist()))
    seen = set()
    for _ in range(200):
        tw = hold.shuffle_spells(st, rng, start=3)
        assert (tw[:3] == st[:3]).all()
        assert spells(tw[3:]) == spells(st[3:])
        seen.add(tw.tobytes())
    assert len(seen) > 10            # and the order really does change


def test_shuffle_random_side_flips_about_half():
    rng = np.random.default_rng(1)
    st = np.tile(np.array([1, 1, 0], np.int8), 400)
    flips = np.mean([(hold.shuffle_spells(st, rng, random_side=True) < 0).sum() / (st != 0).sum() for _ in range(50)])
    assert flips == pytest.approx(0.5, abs=0.03)


def test_twins_are_reproducible():
    rng = np.random.default_rng(0)
    p = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 300)))
    L = legs(p, p * np.exp(rng.normal(0, 0.005, 300)))
    sig = (rng.random(300) < 0.4).astype(float)
    a = hold.twins(L, sig, C, n=200, seed=9)
    b = hold.twins(L, sig, C, n=200, seed=9)
    assert np.array_equal(a, b)


def test_a_random_rule_beats_chance_about_five_percent_of_the_time():
    """The property the first stamp rests on: a rule with no information lands uniformly among its twins."""
    rng = np.random.default_rng(20261218)
    passes, runs = 0, 120
    for i in range(runs):
        p = 100 * np.exp(np.cumsum(rng.normal(0.0002, 0.01, 600)))
        L = legs(p * np.exp(rng.normal(0, 0.003, 600)), p)
        st = np.repeat(rng.random(60) < 0.5, 10).astype(float)          # random 10-day spells in and out
        s = hold.run(L, st, C).total_return
        tw = hold.twins(L, st, C, n=300, seed=i)
        passes += verdict.percentile_among(s, tw) >= 95
    assert 1 <= passes <= 14          # binomial(120, 0.05): mean 6, this band holds with > 99% probability


def test_leverage_pays_the_cash_rate_on_the_borrowed_part():
    cash = [0.001] * 3
    r = hold.run(legs([100] * 3, [100] * 3, cash), [2.0] * 3, 0.0)
    assert r.total_return == pytest.approx(0.999 ** 3 - 1)


def test_twin_drawdowns_match_their_own_equity_curves():
    rng = np.random.default_rng(13)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 300)))
    L = legs(c * np.exp(rng.normal(0, 0.002, 300)), c, [0.0001] * 300)
    tgt = np.repeat(rng.random(30) < 0.5, 10).astype(float)
    dd = hold.twins(L, tgt, 0.0002, n=5, seed=3, stat="max_drawdown")
    tr = hold.twins(L, tgt, 0.0002, n=5, seed=3)
    st = hold.state(tgt.reshape(-1, 1)); r = np.random.default_rng(3)
    for i in range(5):
        tw = hold.shuffle_spells(st, r).astype(float)
        eq = hold.run(L, tw, 0.0002).equity
        assert dd[i] == pytest.approx(hold.max_drawdown(eq)) and tr[i] == pytest.approx(eq[-1] - 1)
