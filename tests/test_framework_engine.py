"""Fill rules, costs and timing of the engine, on hand-built bars where the right answer is obvious."""
import numpy as np
import pandas as pd
import pytest

from baserate.framework import data, engine
from baserate.framework.strategy import CostSpec, ExitSpec, Level
from baserate.framework.twins import SignalEntries
from conftest import hand_md, synthetic_bars, synthetic_md

ONE = ExitSpec(stop=Level("atr", 2.0), target=Level("atr", 1.0), max_hold=5)   # ATR = 1 in hand_md


def run_one(md, signal, exits=ONE, costs=0.0, late=False):
    return engine.run(md, 1, SignalEntries(np.asarray(signal)), exits, costs, late=late)


def only_trade(res):
    assert res.trades[0] == 1
    return float(res.tr_ret[0]), int(res.tr_code[0])


def test_gap_through_stop_fills_at_the_open_not_the_stop():
    # long at 100: stop 98, target 101. Bar 1 opens at 95, through the stop.
    md = hand_md(o=[100, 95, 95], h=[100.5, 96, 96], l=[99.5, 94, 94], c=[100, 95, 95])
    r, code = only_trade(run_one(md, [1, 0, 0]))
    assert code == engine.EXIT_STOP
    assert r == pytest.approx(95 / 100 - 1)          # worse than the stop's -2%


def test_stop_wins_when_one_bar_touches_both():
    md = hand_md(o=[100, 100], h=[100.5, 102], l=[99.5, 97], c=[100, 100])
    r, code = only_trade(run_one(md, [1, 0]))
    assert code == engine.EXIT_STOP and r == pytest.approx(98 / 100 - 1)


def test_target_fills_at_the_target():
    md = hand_md(o=[100, 100.5], h=[100.5, 101.5], l=[99.5, 100], c=[100, 101])
    r, code = only_trade(run_one(md, [1, 0]))
    assert code == engine.EXIT_TARGET and r == pytest.approx(101 / 100 - 1)


def test_short_side_mirrors_the_rules():
    # short at 100: stop 102, target 99. Bar 1 gaps up through the stop to 105.
    md = hand_md(o=[100, 105], h=[100.5, 106], l=[99.5, 104], c=[100, 105])
    r, code = only_trade(run_one(md, [-1, 0]))
    assert code == engine.EXIT_STOP and r == pytest.approx(1 - 105 / 100)
    md = hand_md(o=[100, 99.5], h=[100.5, 99.8], l=[99.5, 98.5], c=[100, 99])
    r, code = only_trade(run_one(md, [-1, 0]))
    assert code == engine.EXIT_TARGET and r == pytest.approx(1 - 99 / 100)


def test_time_exit_at_the_close_counting_the_entry_bar():
    n = 7
    md = hand_md(o=[100] * n, h=[100.4] * n, l=[99.6] * n, c=[100 + 0.1 * i for i in range(n)])
    res = run_one(md, [1] + [0] * (n - 1))
    r, code = only_trade(res)
    assert code == engine.EXIT_TIME
    assert int(res.tr_hold[0]) == 5 and r == pytest.approx(md.c[4] / 100 - 1)


def test_costs_charged_on_both_sides():
    md = hand_md(o=[100, 100.5], h=[100.5, 101.5], l=[99.5, 100], c=[100, 101])
    r, _ = only_trade(run_one(md, [1, 0], costs=0.001))
    assert r == pytest.approx(0.999 * 1.01 * 0.999 - 1)


def test_raising_costs_never_improves_the_result(md):
    sig = (np.arange(len(md)) % 7 == 0).astype(np.int8)
    finals = [run_one(md, sig, costs=CostSpec(flat_bps_per_side=b)).final[0] for b in (0, 2, 5, 20)]
    assert all(a >= b for a, b in zip(finals, finals[1:]))
    base = run_one(md, sig, costs=CostSpec()).final[0]
    assert run_one(md, sig, costs=CostSpec().doubled()).final[0] <= base


def test_one_bar_late_exit_fills_at_the_next_open():
    md = hand_md(o=[100, 100, 96, 96], h=[100.5, 100.2, 97, 97], l=[99.5, 97, 95, 95], c=[100, 98, 96, 96])
    on_time = only_trade(run_one(md, [1, 0, 0, 0]))
    late = only_trade(run_one(md, [1, 0, 0, 0], late=True))
    assert on_time[0] == pytest.approx(98 / 100 - 1)          # stop on bar 1
    assert late[0] == pytest.approx(96 / 100 - 1)             # triggered on bar 1, filled at bar 2's open


def test_flat_bars_earn_cash_and_positions_do_not():
    md = hand_md(o=[100] * 4, h=[100.2] * 4, l=[99.9] * 4, c=[100] * 4, cash=0.001)
    res = run_one(md, [0, 0, 0, 0])
    assert res.final[0] == pytest.approx(1.001 ** 4)


def test_indicators_use_only_data_known_before_the_open():
    bars = synthetic_bars(200, seed=3)
    md = data.build(bars, "SYN", str(bars.index[30].date()))
    raw_atr = data.wilder_atr(bars, 14)
    first = bars.index.get_loc(md.index[0])
    assert md.atr[0] == raw_atr.iloc[first - 1]               # ATR through the PRIOR close
    changed = bars.copy()
    changed.iloc[first + 10, :4] *= 1.5                       # change one bar's prices...
    md2 = data.build(changed, "SYN", str(bars.index[30].date()))
    assert np.array_equal(md.atr[:11], md2.atr[:11])          # ...nothing at or before that bar can see it
    assert np.array_equal(md.prev_range[:11], md2.prev_range[:11])
    assert not np.array_equal(md.atr[11:], md2.atr[11:])


def test_indicators_ignore_the_requested_start():
    bars = synthetic_bars(300, seed=4)
    a = data.build(bars, "SYN", str(bars.index[40].date()))
    b = data.build(bars, "SYN", str(bars.index[100].date()))
    assert np.array_equal(a.atr[60:], b.atr)                  # full-history indicators, then sliced


# ---- the timing contract, enforced on strategies ------------------------------------------------------------------

class _Close:
    """Enter long when the close is above the prior close. ``lag=0`` reads the bar's own close: look-ahead."""
    exits = ONE

    def __init__(self, lag):
        self.lag, self.name = lag, f"close rule lag {lag}"

    def signals(self, md):
        c = pd.Series(md.c, index=md.index)
        up = (c > c.shift(1)).shift(self.lag, fill_value=False) if self.lag else c > c.shift(1)
        return up.astype(np.int8)


def test_a_strategy_that_reads_todays_close_is_refused(md):
    from baserate.framework.strategy import LookAheadError, check_no_lookahead
    with pytest.raises(LookAheadError):
        check_no_lookahead(_Close(lag=0), md)


def test_an_honest_strategy_passes_the_lookahead_check(md):
    from baserate.framework.strategy import RandomEntries, check_no_lookahead
    check_no_lookahead(_Close(lag=1), md)
    check_no_lookahead(RandomEntries(exits=ONE, p=0.2, seed=1), md)
