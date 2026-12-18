"""baserate.framework.hold — positions held while a signal is on, on daily bars, and their random twins.

The v1 engine exits on a stop, a target or a time limit. Many popular rules don't: they hold *while* something is
true ("long while price is above the filter", "flat while the market is noisy"). This module runs those.

**Timing.** ``target[t]`` is the position held during bar *t*, entered at bar *t*'s open, and may use data through
the close of bar *t-1* only (the same contract ``strategy.check_no_lookahead`` enforces). A change of position is
filled at the open.

**Returns, per bar**, with ``p0`` the position held into the open and ``p1`` the one held from it:

* the gap, previous close to this open, earns ``p0 · (open / prev_close − 1)``;
* trading at the open costs ``|p1 − p0| · cost`` (one side per unit traded, so a flip from long to short pays two);
* the session, open to close, earns ``p1 · (close / open − 1)``;
* the share of equity not in the market, ``1 − Σ|p1|``, earns that day's cash yield; when positions add up to more
  than the account (Kelly sizing), the borrowed part pays the same rate. Real margin rates are higher, so that is
  generous to leverage.

Positions are fractions of equity (+1 = all of it long, −0.5 = half of it short), rebalanced to the target at
each open and marked at each close. Several legs (a pairs trade) are columns of ``target``, each with its own
prices. Shorting is assumed to cost nothing to borrow: that's generous to the strategy, and episodes say so.

**Twins.** A twin keeps the strategy's own in-market stretches ("spells") and flat stretches, every one with its
exact length and side, and deals them out in a random order. The number of trades, the time in the market and
the distribution of holding times are the strategy's; only *when* differs. ``random_side=True`` also flips each
spell's side by coin toss, for rules whose direction is part of what's being tested.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Legs:
    """Prices for one or more instruments over the same bars: arrays of shape (T,) or (T, k)."""
    o: np.ndarray
    c: np.ndarray
    cash: np.ndarray          # simple daily yield earned by un-invested equity on bar t

    def __post_init__(self):
        self.o = np.asarray(self.o, float).reshape(len(self.o), -1)
        self.c = np.asarray(self.c, float).reshape(len(self.c), -1)
        self.cash = np.asarray(self.cash, float)
        if self.o.shape != self.c.shape or len(self.cash) != len(self.o):
            raise ValueError("open, close and cash must cover the same bars")

    @property
    def gap(self) -> np.ndarray:            # previous close to this open; 0 on the first bar
        g = np.zeros_like(self.o)
        g[1:] = self.o[1:] / self.c[:-1] - 1
        return g

    @property
    def session(self) -> np.ndarray:        # this open to this close
        return self.c / self.o - 1


def _as_2d(target, k: int) -> np.ndarray:
    t = np.asarray(target, float)
    t = t.reshape(t.shape[0], -1) if t.ndim <= 2 else t
    if t.shape[1] != k:
        raise ValueError(f"target has {t.shape[1]} legs, prices have {k}")
    return t


def log_growth(legs: Legs, target: np.ndarray, cost: float) -> np.ndarray:
    """Per-bar log growth of equity. ``target``: (T, k) for one path, or (N, T, k) for N paths at once."""
    gap, ses, cash = legs.gap, legs.session, legs.cash
    p1 = target
    p0 = np.zeros_like(p1)
    p0[..., 1:, :] = p1[..., :-1, :]
    traded = np.abs(p1 - p0).sum(-1)
    invested = np.abs(p1).sum(-1)
    g = (np.log1p((p0 * gap).sum(-1)) + np.log1p(-traded * cost) + np.log1p((p1 * ses).sum(-1))
         + np.log1p((1 - invested) * cash))
    return g


@dataclass
class HoldResult:
    equity: np.ndarray        # equity at each close, base 1.0 at the first open
    target: np.ndarray        # (T, k) positions actually held
    trades: int               # spells in the market
    exposure: float           # share of bars with any position

    @property
    def total_return(self) -> float:
        return float(self.equity[-1] - 1)


def run(legs: Legs, target, cost: float, late: bool = False) -> HoldResult:
    """One strategy path. ``cost`` is per side, as a fraction (2 bps = 0.0002). ``late`` fills every change one
    bar later than the rule says (the held position lags by a bar)."""
    t = _as_2d(target, legs.o.shape[1])
    if late:
        t = np.vstack([np.zeros((1, t.shape[1])), t[:-1]])
    eq = np.exp(np.cumsum(log_growth(legs, t, cost)))
    st = state(t)
    return HoldResult(equity=eq, target=t, trades=int(np.sum(_spells(st)[2] != 0)), exposure=float(np.mean(st != 0)))


# ---- spells and twins ----------------------------------------------------------------------------------------------

def state(target: np.ndarray) -> np.ndarray:
    """One label per bar: 0 flat, otherwise the sign of the first non-zero leg (+1 / -1)."""
    t = np.asarray(target, float).reshape(len(target), -1)
    first = np.where(t != 0, t, np.nan)
    lead = np.array([row[~np.isnan(row)][0] if np.any(~np.isnan(row)) else 0.0 for row in first])
    return np.sign(lead).astype(np.int8)


def _spells(st: np.ndarray):
    """Runs of the same state: (starts, lengths, values)."""
    st = np.asarray(st)
    if len(st) == 0:
        return np.array([], int), np.array([], int), np.array([], st.dtype)
    edge = np.flatnonzero(np.diff(st) != 0) + 1
    starts = np.r_[0, edge]
    lengths = np.diff(np.r_[starts, len(st)])
    return starts, lengths, st[starts]


def shuffle_spells(st: np.ndarray, rng: np.random.Generator, start: int = 0, random_side: bool = False) -> np.ndarray:
    """A twin of state series ``st``: from bar ``start`` on, its flat spells and in-market spells are each dealt
    into the same slots in a random order (in-market spells only into in-market slots), so every spell keeps its
    length. Bars before ``start`` (the rule's warm-up) stay as they are."""
    st = np.asarray(st, np.int8)
    head, tail = st[:start], st[start:]
    starts, lengths, values = _spells(tail)
    active = values != 0
    order_a = rng.permutation(np.flatnonzero(active))
    order_f = rng.permutation(np.flatnonzero(~active))
    slots_a, slots_f = np.flatnonzero(active), np.flatnonzero(~active)
    pick = np.empty(len(values), int)
    pick[slots_a], pick[slots_f] = order_a, order_f
    vals = values[pick].copy()
    if random_side and active.any():
        flip = rng.random(active.sum()) < 0.5
        vals[slots_a] = np.where(flip, -vals[slots_a], vals[slots_a])
    out = np.repeat(vals, lengths[pick])
    return np.r_[head, out].astype(np.int8)


def twins(legs: Legs, target, cost: float, n: int, seed: int, start: int = 0, random_side: bool = False,
          unit: np.ndarray | None = None, chunk: int = 500, stat: str = "total_return") -> np.ndarray:
    """Total returns (or, with ``stat="max_drawdown"``, worst drawdowns) of ``n`` spell-shuffled twins.

    A twin's position on bar t is its shuffled state times ``unit[t]``, the strategy's position per unit of state
    on that bar (for one leg, just 1; for a pairs trade, that day's hedge weights). By default ``unit`` is read off
    the strategy's own positions where it's in the market, and set to the leg's sign pattern elsewhere.
    """
    t = _as_2d(target, legs.o.shape[1])
    st = state(t)
    if unit is None:
        unit = np.where(st[:, None] != 0, t / np.where(st == 0, 1, st)[:, None], 0.0)
        if np.any(st != 0):
            typical = unit[st != 0].mean(0)
            unit[st == 0] = typical
    unit = np.asarray(unit, float).reshape(len(t), -1)
    rng = np.random.default_rng(seed)
    out = np.empty(n)
    for a in range(0, n, chunk):
        m = min(chunk, n - a)
        sts = np.stack([shuffle_spells(st, rng, start, random_side) for _ in range(m)])
        paths = sts[:, :, None] * unit[None, :, :]
        g = log_growth(legs, paths, cost)
        if stat == "total_return":
            out[a:a + m] = np.exp(g.sum(-1)) - 1
        elif stat == "max_drawdown":
            lg = np.cumsum(g, -1)
            out[a:a + m] = np.exp((lg - np.maximum(np.maximum.accumulate(lg, -1), 0.0)).min(-1)) - 1
        else:
            raise ValueError(f"unknown stat {stat!r}")
    return out


def max_drawdown(equity) -> float:
    """Worst fall from a running peak, the starting 1.0 included."""
    eq = np.r_[1.0, np.asarray(equity, float)]
    return float((eq / np.maximum.accumulate(eq) - 1).min())
