"""baserate.framework.strategy — what a strategy is, and the rules it exits by.

A strategy here is only two things: **when it enters** (a signal per bar) and **how it gets out** (an
``ExitSpec``). Everything else — sizing, costs, the cash yield on flat days, fills — is the engine's job and
is identical for the strategy and its random-entry twins. That is the point: when the twins share every rule
but the entries, any difference in results belongs to the entries.

Timing contract (enforced by tests): a signal on bar *t* may use data through the **close of t-1** only, and
fills at the **open of t**.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Protocol

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Level:
    """A stop or target placed a fixed distance from the entry price.

    kind="atr": ``value`` multiples of ATR (ATR known before the open of the entry bar).
    kind="pct": ``value`` as a fraction of the entry price (0.02 = 2%).
    """
    kind: Literal["atr", "pct"]
    value: float

    def distance(self, entry_price: np.ndarray, atr: float | np.ndarray) -> np.ndarray:
        if self.kind == "atr":
            return self.value * atr
        if self.kind == "pct":
            return self.value * entry_price
        raise ValueError(f"unknown level kind {self.kind!r}")


@dataclass(frozen=True)
class ExitSpec:
    """How every position — the strategy's and each twin's — gets out.

    stop     — loss-side level, or None for no stop
    target   — profit-side level, or None for no target
    max_hold — bars held including the entry bar; exits at that bar's close. None = no time exit.
    """
    stop: Level | None = None
    target: Level | None = None
    max_hold: int | None = None

    def __post_init__(self):
        if self.stop is None and self.target is None and self.max_hold is None:
            raise ValueError("an ExitSpec needs at least one of stop, target or max_hold")
        if self.max_hold is not None and self.max_hold < 1:
            raise ValueError("max_hold counts the entry bar, so it must be >= 1")


@dataclass(frozen=True)
class CostSpec:
    """Per-side trading costs.

    Every fill is charged the **larger** of a flat rate and the pessimistic first-principles model in
    ``baserate.execution`` evaluated at the position's actual size. For liquid ETFs at retail size the two are
    close (the model gives ~1.6-1.9 bps on SPY); the model only bites for thinner instruments or large size.
    """
    flat_bps_per_side: float = 2.0
    use_model: bool = True
    account_size: float = 25_000.0
    multiplier: float = 1.0          # 2.0 for the doubled-cost robustness check

    def doubled(self) -> "CostSpec":
        return CostSpec(self.flat_bps_per_side, self.use_model, self.account_size, self.multiplier * 2.0)


@dataclass
class RunConfig:
    ticker: str
    start: str
    end: str | None = None
    n_twins: int = 10_000
    seed: int = 20261213
    split_date: str | None = None            # default: midpoint of the window by trading days
    cash: Literal["DGS3MO", "IRX", "none"] = "DGS3MO"
    atr_len: int = 14
    costs: CostSpec = field(default_factory=CostSpec)


class Strategy(Protocol):
    name: str
    exits: ExitSpec

    def signals(self, md) -> pd.Series:
        """+1 enter long, -1 enter short, 0 nothing; indexed like ``md.index``. Bar t may use data through
        the close of t-1 only. Ignored on bars where the strategy is already in a position."""
        ...


@dataclass
class RandomEntries:
    """A strategy that enters by dice roll: on each flat bar, enter with probability ``p``.

    It exists for Episode 0 (where the 'claim' is itself random) and for the behavioural tests: a strategy that
    *is* chance should pass "beats chance" about 5% of the time.
    """
    exits: ExitSpec
    p: float = 0.2
    p_long: float = 1.0
    seed: int = 1
    name: str = "random entries"

    def signals(self, md) -> pd.Series:
        rng = np.random.default_rng(self.seed)
        u = rng.random(len(md.index))
        side = np.where(rng.random(len(md.index)) < self.p_long, 1, -1) if self.p_long < 1.0 else 1
        return pd.Series(np.where(u < self.p, side, 0).astype(np.int8), index=md.index)


class LookAheadError(RuntimeError):
    """A strategy's signal on bar t changed when bar t or later was changed: it is reading the future."""


def check_no_lookahead(strategy, md, points=(0.25, 0.5, 0.75), seed=0) -> None:
    """Enforce the timing contract by experiment, not by trust.

    For each cut point t, every price from bar t onward (open, high, low and close) and every derived input from
    bar t+1 onward (ATR, volume, range, cash: those already describe the bar before) is scrambled, and the
    strategy's signals are recomputed. Signals on bars 0..t must not change: a signal on bar t may use data
    through the close of t-1 only. Raises ``LookAheadError`` naming the first bar that moved.
    """
    from dataclasses import replace

    base = np.asarray(strategy.signals(md), dtype=float)
    rng = np.random.default_rng(seed)
    n = len(md)
    for frac in points:
        t = int(n * frac)
        if not 1 <= t < n - 1:
            continue

        def scramble(a, start):
            a = np.array(a, dtype=float, copy=True)
            a[start:] *= rng.uniform(0.7, 1.3, n - start)
            return a

        md2 = replace(md, o=scramble(md.o, t), h=scramble(md.h, t), l=scramble(md.l, t), c=scramble(md.c, t),
                      atr=scramble(md.atr, t + 1), cash=scramble(md.cash, t + 1), adv=scramble(md.adv, t + 1),
                      prev_range=scramble(md.prev_range, t + 1))
        moved = np.flatnonzero(np.asarray(strategy.signals(md2), dtype=float)[: t + 1] != base[: t + 1])
        if moved.size:
            k = int(moved[0])
            raise LookAheadError(f"{getattr(strategy, 'name', strategy)!s}: the signal on {md.index[k].date()} "
                                 f"changed when bars from {md.index[t].date()} on were changed")
