"""Twins, robustness halves, the stamps, and the property the whole framework rests on: a strategy that IS
chance passes "beats chance" about 5% of the time."""
import json

import numpy as np
import pytest

from baserate.framework import benchmark, engine, results, robustness, verdict
from baserate.framework.strategy import CostSpec, ExitSpec, Level, RandomEntries, RunConfig
from baserate.framework.twins import SignalEntries, TwinEntries, calibrate
from conftest import synthetic_md

EXITS = ExitSpec(stop=Level("atr", 2.0), target=Level("atr", 1.0), max_hold=10)


# ---- stamps --------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("strategy,twins,pct", [
    (5.0, [1, 2, 3, 4], 100.0),
    (2.5, [1, 2, 3, 4], 50.0),
    (3.0, [1, 2, 3, 4], 50.0),          # a tie is not "below"
    (0.0, [1, 2, 3, 4], 0.0),
])
def test_percentile_counts_twins_strictly_below(strategy, twins, pct):
    assert verdict.percentile_among(strategy, np.array(twins)) == pct


def test_p_value_counts_ties_against_the_strategy():
    assert verdict.p_value(3.0, np.array([1, 2, 3, 4])) == pytest.approx(3 / 5)


def _check(s, b):
    return robustness.Check("x", s, b)


@pytest.mark.parametrize("pct,chance,odds", [(94.99, False, False), (95.0, True, False), (96.99, True, False),
                                             (97.0, True, True), (100.0, True, True)])
def test_stamp_thresholds(pct, chance, odds):
    twins = np.arange(10_000, dtype=float)
    s = twins[int(round(pct * 100))] - 0.5 if pct < 100 else 1e9    # exactly pct% of twins strictly below
    st = verdict.stamps(s, twins, [_check(1, 0)])
    assert st["beats_chance"]["passed"] is chance
    assert st["beats_real_world_odds"]["passed"] is odds
    assert not (st["beats_real_world_odds"]["passed"] and not st["beats_chance"]["passed"])   # 3 implies 1


@pytest.mark.parametrize("checks,passed", [
    ([(2, 1)] * 5, True),
    ([(2, 1)] * 4 + [(1, 1)], False),        # a tie fails
    ([(2, 1)] * 4 + [(0.5, 1)], False),
    ([(0.5, 1)] + [(2, 1)] * 4, False),
])
def test_beats_voo_needs_every_check(checks, passed):
    st = verdict.stamps(1.0, np.zeros(10), [_check(s, b) for s, b in checks])
    assert st["beats_voo"]["passed"] is passed


# ---- robustness ----------------------------------------------------------------------------------------------------

def test_halves_cover_the_window_without_overlap(md):
    a = robustness.split_point(md.index)
    assert 0 < a < len(md)
    first, second = set(range(0, a)), set(range(a, len(md)))
    assert not first & second and first | second == set(range(len(md)))
    b = benchmark.buy_and_hold(md)
    h1, h2 = b.segment(0, a - 1), b.segment(a, len(md) - 1)
    assert (1 + h1) * (1 + h2) == pytest.approx(1 + b.total_return)    # segments chain to the whole


def test_split_date_is_respected(md):
    d = md.index[100]
    a = robustness.split_point(md.index, str(d.date()))
    assert md.index[a - 1] == d


# ---- twins ---------------------------------------------------------------------------------------------------------

def test_twins_match_the_strategy_trade_count_on_average(md):
    strat = RandomEntries(exits=EXITS, p=0.15, seed=7)
    S = engine.run(md, 1, SignalEntries(strat.signals(md).to_numpy()), EXITS, 0.0)
    cal = calibrate(int(S.entries[0]), int(S.flat_bars[0]), int(S.long_entries[0]))
    Tw = engine.run(md, 2000, TwinEntries(2000, cal.p, cal.p_long, seed=1), EXITS, 0.0)
    assert np.median(Tw.entries) == pytest.approx(S.entries[0], rel=0.1)
    assert cal.p_long == 1.0 and (Tw.tr_side > 0).all()                  # long-only strategy, long-only twins


def test_short_mix_is_carried_to_the_twins(md):
    strat = RandomEntries(exits=EXITS, p=0.15, p_long=0.5, seed=8)
    S = engine.run(md, 1, SignalEntries(strat.signals(md).to_numpy()), EXITS, 0.0)
    cal = calibrate(int(S.entries[0]), int(S.flat_bars[0]), int(S.long_entries[0]))
    Tw = engine.run(md, 2000, TwinEntries(2000, cal.p, cal.p_long, seed=1), EXITS, 0.0)
    assert np.mean(Tw.tr_side > 0) == pytest.approx(cal.p_long, abs=0.03)


def _evaluate(md, seed, n_twins=300):
    strat = RandomEntries(exits=EXITS, p=0.15, seed=seed)
    cfg = RunConfig("SYN", str(md.index[0].date()), n_twins=n_twins, seed=seed + 10_000, cash="none",
                    costs=CostSpec(flat_bps_per_side=2.0, use_model=False))
    return results.evaluate(strat, md, benchmark.buy_and_hold(md), cfg)


def test_same_seed_same_results(md):
    a, b = _evaluate(md, 3), _evaluate(md, 3)
    for r in (a, b):
        r["meta"].pop("run")
    assert json.dumps(results._clean(a), sort_keys=True) == json.dumps(results._clean(b), sort_keys=True)


def test_results_json_has_no_absolute_paths(md, tmp_path):
    p = results.write_json(_evaluate(md, 4), tmp_path / "r.json")
    text = p.read_text()
    assert "/Users/" not in text and "/Volumes/" not in text and "/home/" not in text


def test_a_random_strategy_beats_chance_about_five_percent_of_the_time():
    """The framework's founding property. A strategy whose entries are dice rolls is exchangeable with its twins,
    so it should clear the 95th percentile about 5% of the time — no more (the test would be too easy) and not
    much less (it would be impossible). 300 independent strategies, 300 twins each."""
    md = synthetic_md(n=250, seed=11)
    n_strats, n_twins = 300, 300
    passes = 0
    for k in range(n_strats):
        strat = RandomEntries(exits=EXITS, p=0.15, seed=100 + k)
        S = engine.run(md, 1, SignalEntries(strat.signals(md).to_numpy()), EXITS, 0.0, record_daily=())
        cal = calibrate(int(S.entries[0]), int(S.flat_bars[0]), int(S.long_entries[0]))
        Tw = engine.run(md, n_twins, TwinEntries(n_twins, cal.p, seed=5000 + k), EXITS, 0.0, record_daily=())
        passes += verdict.percentile_among(S.final[0] - 1, Tw.final - 1) >= verdict.CHANCE_PCT
    rate = passes / n_strats
    # binomial(300, ~0.05): mean 15, sd ~3.8. A 99.9% band is about 4..28.
    assert 4 <= passes <= 28, f"pass rate {rate:.3f}"
