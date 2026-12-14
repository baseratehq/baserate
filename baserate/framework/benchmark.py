"""baserate.framework.benchmark — doing nothing: buy at the first open, hold, dividends reinvested.

VOO is the benchmark the channel names. It only exists from 2010-09-09, so a window starting earlier uses SPY
throughout (no splicing), as Episode 0 did; ``ticker`` records which was used. No extra expense-ratio charge is
applied: an ETF's fee is already inside its adjusted price. The benchmark pays no trading costs.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .data import MarketData

VOO_START = pd.Timestamp("2010-09-09")


def choose_ticker(start: str) -> str:
    return "VOO" if pd.Timestamp(start) >= VOO_START else "SPY"


@dataclass
class Benchmark:
    ticker: str
    curve: np.ndarray          # equity multiple at each bar's close, base 1.0 at the first open

    @property
    def total_return(self) -> float:
        return float(self.curve[-1] - 1)

    def segment(self, a: int, b: int) -> float:
        """Return from the close of bar a-1 (or the first open if a == 0) to the close of bar b."""
        base = 1.0 if a == 0 else self.curve[a - 1]
        return float(self.curve[b] / base - 1)


def buy_and_hold(md: MarketData) -> Benchmark:
    """Benchmark curve from a MarketData window of the benchmark instrument itself."""
    return Benchmark(ticker=md.ticker, curve=md.c / md.o[0])


def aligned(bench_md: MarketData, index: pd.DatetimeIndex) -> Benchmark:
    """Benchmark on another instrument, aligned to the strategy's bars (forward-filled over any gaps)."""
    s = pd.Series(bench_md.c, index=bench_md.index).reindex(index).ffill()
    if s.isna().any():
        raise ValueError(f"{bench_md.ticker} has no data at the start of the strategy window")
    first_open = float(pd.Series(bench_md.o, index=bench_md.index).reindex(index).iloc[0])
    return Benchmark(ticker=bench_md.ticker, curve=s.to_numpy(float) / first_open)
