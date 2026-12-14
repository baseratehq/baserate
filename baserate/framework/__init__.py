"""baserate.framework — run a strategy against chance, doing nothing, and the real-world odds.

    from baserate.framework import data, results, strategy
    md = data.load("SPY", "2006-01-03")
    res = results.evaluate(my_strategy, md, bench, strategy.RunConfig("SPY", "2006-01-03"))

Modules: strategy (rules and settings), data (bars + indicators, no look-ahead), sources (free data only),
engine (one engine for strategy and twins), twins (dice-roll entries), benchmark (buy and hold),
robustness (halves, doubled costs, one bar late), verdict (the three stamps), results (evaluate + results.json),
charts (brand charts), cli (python -m baserate.framework).
"""
from . import benchmark, data, engine, results, robustness, strategy, twins, verdict  # noqa: F401
