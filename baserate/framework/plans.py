"""baserate.framework.plans — ways of putting a lump of cash to work: all at once, in parts, or on a dip.

The other engines score a rule over one long window. A buying plan is different: it starts with cash, ends fully
invested, and the question is how the *same plan* does from every possible start month. So everything here is worked
out per start.

**Timing.** Purchases fill at a bar's open. A dip signal on the close of bar *t-1* buys at the open of bar *t*. Each
start has a valuation bar *e*, the first open after the plan is over, where every plan is marked. By then the lump
sum, the parts and the dip buyer all hold the same thing, so the percentage gap between them stays put from there on.

**Cash.** Waiting money earns ``cash[t]`` from the open of bar *t* to the open of bar *t+1*.

**Costs.** One side on every purchase. Nothing is sold at the end. Taxes are ignored.

**Chance, for a dip rule.** Every twin is a *scrambled market*: the same real days in a different order, shuffled in
blocks of about a month, with the whole rule run again on it. Volatile spells mostly survive the shuffle; any link
between today's dip and next year's return doesn't. The score is ``timing_skill``: the average result, less what the
same waits would have earned if they were dealt to every start month alike.

The first design dealt the rule's own waits to different start months (``dip_twins``). On made-up prices with no signal
it let about 10% of rules past a 5% bar: neighbouring start months share dips, and within one price history a low is
followed by a rise a little too often, by construction. It is kept for comparison only.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class Market:
    index: pd.DatetimeIndex
    o: np.ndarray                 # fill prices
    c: np.ndarray                 # closing prices: signals and drawdowns
    cash: np.ndarray              # simple yield earned over bar t, known before it

    def __post_init__(self):
        self.o, self.c, self.cash = (np.asarray(x, float) for x in (self.o, self.c, self.cash))
        if not len(self.index) == len(self.o) == len(self.c) == len(self.cash):
            raise ValueError("index, open, close and cash must cover the same bars")
        self.k = np.concatenate([[1.0], np.cumprod(1 + self.cash)])      # k[j] / k[i]: $1 of cash, open i to open j

    def without_interest(self) -> "Market":
        return Market(self.index, self.o, self.c, np.zeros(len(self.o)))


@dataclass
class Starts:
    """Start bars, the monthly bars of each plan (one row per start), and the valuation bars."""
    i: np.ndarray                 # (M,)
    monthly: np.ndarray           # (M, L): first trading bar of months m .. m+L-1
    e: np.ndarray                 # (M,)


def month_starts(index: pd.DatetimeIndex, months: int, first: str | None = None) -> Starts:
    """Every start month whose whole plan fits. ``first`` ('YYYY-MM') skips a partial first month."""
    per = index.to_period("M")
    bars = np.flatnonzero(np.r_[True, per[1:] != per[:-1]])
    if first is not None:
        bars = bars[per[bars] >= pd.Period(first, "M")]
    if not (np.diff(per[bars].year * 12 + per[bars].month) == 1).all():
        raise ValueError("a calendar month has no trading days")
    n = len(bars) - months
    if n < 1:
        raise ValueError("not enough history for one plan")
    grid = np.arange(n)[:, None] + np.arange(months + 1)
    b = bars[grid]
    return Starts(i=b[:, 0], monthly=b[:, :-1], e=b[:, -1])


# ---- ending values, per $1 of starting cash --------------------------------------------------------------------------

def lump(m: Market, s: Starts, cost: float) -> np.ndarray:
    return (1 - cost) * m.o[s.e] / m.o[s.i]


def stay_in_cash(m: Market, s: Starts) -> np.ndarray:
    return m.k[s.e] / m.k[s.i]


def _parts(m: Market, i: int, e: int, buys: np.ndarray, cost: float) -> float:
    """Equal parts at ``buys``; the interest goes in with the last one."""
    n = len(buys)
    early, last = buys[:-1], buys[-1]
    left = m.k[last] / m.k[i] - np.sum(m.k[last] / m.k[early]) / n
    return (1 - cost) * (np.sum(m.o[e] / m.o[early]) / n + left * m.o[e] / m.o[last])


def dca_bars(s: Starts, every: int | None = None) -> list[np.ndarray]:
    """Purchase bars for each start: monthly, or every ``every`` bars until the plan is over."""
    if every is None:
        return list(s.monthly)
    return [np.arange(i, e, every) for i, e in zip(s.i, s.e)]


def dca(m: Market, s: Starts, cost: float, every: int | None = None, late: int = 0) -> np.ndarray:
    return np.array([_parts(m, i, e, np.minimum(b + late, e), cost)
                     for i, e, b in zip(s.i, s.e, dca_bars(s, every))])


def average_share(n: int) -> float:
    """Average share invested over a plan of ``n`` equal parts, ignoring price moves: (n + 1) / 2n."""
    return (n + 1) / (2 * n)


def steady_mix(m: Market, s: Starts, cost: float, share: float) -> np.ndarray:
    """``share`` in the market from day one, the rest in cash, rebalanced at each month's first open."""
    b = np.column_stack([s.monthly, s.e])
    v = np.full(len(s.i), 1 - share * cost)
    for j in range(b.shape[1] - 1):
        up = share * m.o[b[:, j + 1]] / m.o[b[:, j]]
        safe = (1 - share) * m.k[b[:, j + 1]] / m.k[b[:, j]]
        v = v * (up + safe)
        if j < b.shape[1] - 2:
            v = v * (1 - np.abs(up / (up + safe) - share) * cost)
    return v


# ---- buying the dip --------------------------------------------------------------------------------------------------

def dip_waits(m: Market, s: Starts, drop: float, lookback: int = 252) -> np.ndarray:
    """Bars each start waits before buying; -1 when no dip came and the money goes in at the deadline."""
    high = pd.Series(m.c).rolling(lookback, min_periods=1).max().to_numpy()
    hit = np.flatnonzero(m.c <= (1 - drop) * high)
    buy = np.append(hit + 1, np.iinfo(np.int64).max)            # the open after each qualifying close
    first = buy[np.searchsorted(buy, s.i)]                      # a dip on the close before day one buys on day one
    return np.where(first < s.e, first - s.i, -1)


def buy_after(m: Market, s: Starts, waits: np.ndarray, cost: float, late: int = 0) -> np.ndarray:
    """All in after ``waits`` bars (-1, or past the end: at the deadline). ``waits`` may be (..., M)."""
    b = np.where(waits < 0, s.e, np.minimum(s.i + waits + late, s.e))
    return (1 - cost) * (m.k[b] / m.k[s.i]) * (m.o[s.e] / m.o[b])


def shuffle_blocks(n: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """A random order of 0..n-1 that keeps runs of neighbours together (geometric lengths, random cut points)."""
    order = np.roll(np.arange(n), -int(rng.integers(n)))
    cuts = np.flatnonzero(rng.random(n - 1) < 1 / mean_block) + 1
    blocks = np.split(order, cuts)
    return np.concatenate([blocks[j] for j in rng.permutation(len(blocks))])


def dip_twins(m: Market, s: Starts, waits: np.ndarray, cost: float, n: int, seed: int,
              mean_block: float = 24) -> np.ndarray:
    """Average ending value of each of ``n`` twins."""
    rng = np.random.default_rng(seed)
    out = np.empty(n)
    for a in range(0, n, 1000):
        w = np.stack([waits[shuffle_blocks(len(waits), mean_block, rng)] for _ in range(min(1000, n - a))])
        out[a: a + len(w)] = buy_after(m, s, w, cost).mean(axis=1)
    return out


def scramble(m: Market, rng: np.random.Generator, mean_block: float = 21) -> Market:
    """The same days in a different order. Each day keeps its own gap and session; cash rates stay on the calendar."""
    return reorder(m, shuffle_blocks(len(m.o), mean_block, rng))


def reorder(m: Market, j: np.ndarray) -> Market:
    prev = np.concatenate([[m.o[0]], m.c[:-1]])
    gap, day = (m.o / prev)[j], (m.c / m.o)[j]
    c = m.o[0] * np.cumprod(gap * day)
    return Market(m.index, c / day, c, m.cash)


def timing_skill(m: Market, s: Starts, waits: np.ndarray, cost: float) -> float:
    """Average ending value, less the average over every pairing of a start month with one of the rule's waits."""
    w, count = np.unique(waits, return_counts=True)
    every_pair = buy_after(m, s, np.broadcast_to(w[:, None], (len(w), len(s.i))), cost).mean(axis=1)
    return float(buy_after(m, s, waits, cost).mean() - every_pair @ count / count.sum())


def scrambled_skill(m: Market, s: Starts, drops: tuple, cost: float, n: int, seed: int) -> np.ndarray:
    """``timing_skill`` of each dip rule on ``n`` scrambled markets: shape (n, len(drops))."""
    rng = np.random.default_rng(seed)
    out = np.empty((n, len(drops)))
    for q in range(n):
        x = scramble(m, rng)
        out[q] = [timing_skill(x, s, dip_waits(x, s, d), cost) for d in drops]
    return out


# ---- along the way, and how sure we are ------------------------------------------------------------------------------

def worst_drops(m: Market, s: Starts, buys: list[np.ndarray], cost: float) -> np.ndarray:
    """Largest fall of the whole account (cash included) from its own high, on closes, for each start.

    ``buys`` lists each start's purchase bars, equal parts, the interest going in with the last. A purchase at the
    valuation bar never touches the path."""
    out = np.empty(len(s.i))
    for j, (i, e, b) in enumerate(zip(s.i, s.e, buys)):
        n, cash, shares, val = len(b), 1.0, 0.0, []
        edges = np.append(b, e)
        if b[0] > i:                                            # waiting before the first purchase
            val.append(m.k[i + 1: b[0] + 1] / m.k[i])
            cash = m.k[b[0]] / m.k[i]
        for q in range(n):
            a, z = edges[q], edges[q + 1]
            spend = cash if q == n - 1 else 1.0 / n
            shares += spend * (1 - cost) / m.o[a] if a < e else 0.0
            cash -= spend
            if z > a:
                val.append(shares * m.c[a:z] + cash * m.k[a + 1: z + 1] / m.k[a])
                cash *= m.k[z] / m.k[a]
        v = np.concatenate(val)
        out[j] = (v / np.maximum.accumulate(np.maximum(v, 1.0)) - 1).min()
    return out


def bootstrap_ranges(x: np.ndarray, n: int, seed: int, mean_block: float = 24) -> tuple[float, float]:
    """95% range for the mean of an autocorrelated series, by stationary block bootstrap."""
    rng = np.random.default_rng(seed)
    M = len(x)
    idx = rng.integers(M, size=n)
    tot = np.zeros(n)
    for _ in range(M):
        tot += x[idx]
        idx = np.where(rng.random(n) < 1 / mean_block, rng.integers(M, size=n), (idx + 1) % M)
    lo, hi = np.percentile(tot / M, [2.5, 97.5])
    return float(lo), float(hi)
