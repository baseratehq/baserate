"""baserate.framework.robustness — the three extra hurdles inside the "beats VOO" stamp.

1. **Split halves.** One continuous run, measured on each half of the window (an open position is marked to
   market at the split), against the benchmark over the same two segments. Halves split at the midpoint by
   trading days unless a split date is given; they cover the window with no overlap.
2. **Costs doubled.** The strategy rerun with every fill's cost doubled.
3. **One bar late.** Every entry and every exit moved to the next bar's open.

Only the strategy is rerun for 2 and 3; the twins are not needed for these checks.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from . import engine
from .benchmark import Benchmark
from .data import MarketData
from .strategy import CostSpec, ExitSpec
from .twins import SignalEntries


@dataclass
class Check:
    name: str
    strategy_return: float
    benchmark_return: float

    @property
    def passed(self) -> bool:
        return self.strategy_return > self.benchmark_return       # a tie fails

    def to_dict(self) -> dict:
        return {**asdict(self), "passed": self.passed}


def split_point(index: pd.DatetimeIndex, split_date: str | None = None) -> int:
    """First bar of the second half. Half 1 = bars [0, a-1], half 2 = bars [a, T-1]."""
    a = len(index) // 2 if split_date is None else int(index.searchsorted(pd.Timestamp(split_date), side="right"))
    if not 0 < a < len(index):
        raise ValueError("split point must leave at least one bar in each half")
    return a


def halves(strategy_daily: np.ndarray, bench: Benchmark, a: int) -> tuple[Check, Check]:
    eq = strategy_daily
    h1 = Check("first half", float(eq[a - 1] - 1), bench.segment(0, a - 1))
    h2 = Check("second half", float(eq[-1] / eq[a - 1] - 1), bench.segment(a, len(eq) - 1))
    return h1, h2


def rerun_strategy(md: MarketData, signal: np.ndarray, exits: ExitSpec, costs: CostSpec, late: bool = False) -> float:
    sig = np.r_[0, signal[:-1]].astype(np.int8) if late else signal
    res = engine.run(md, 1, SignalEntries(sig), exits, costs, late=late, record_daily=())
    return float(res.final[0] - 1)


def all_checks(md: MarketData, signal: np.ndarray, exits: ExitSpec, costs: CostSpec, strategy_daily: np.ndarray,
               bench: Benchmark, split_date: str | None = None) -> dict:
    a = split_point(md.index, split_date)
    full = Check("full window", float(strategy_daily[-1] - 1), bench.total_return)
    h1, h2 = halves(strategy_daily, bench, a)
    dbl = Check("costs doubled", rerun_strategy(md, signal, exits, costs.doubled()), bench.total_return)
    late = Check("one bar late", rerun_strategy(md, signal, exits, costs, late=True), bench.total_return)
    return dict(split_date=str(md.index[a - 1].date()), checks=[full, h1, h2, dbl, late])
