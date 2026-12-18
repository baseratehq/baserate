"""Episode 1's rules: one textbook trading rule wrapped around each of the "quant equations".

Every function takes full daily history (adjusted closes, oldest first) and returns the **position for each bar**,
where the position on bar t was decided from closes through t-1 and is entered at bar t's open (the contract
``baserate.framework.hold`` and ``strategy.check_no_lookahead`` use). Each also returns the first bar on which the
rule's inputs are complete; before it the rule is flat.

These are the rules frozen before any run (plan section 9). Change one and the results are a different test.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from baserate.quant import entropy, hawkes, hurst, kalman, ou


@dataclass
class Signal:
    target: np.ndarray        # (T,) or (T, legs): position held on each bar
    first_valid: int          # first bar the rule can act on


def _to_bar(decided_at_close: np.ndarray, first_decision: int) -> Signal:
    """A decision made at close t becomes the position held on bar t+1."""
    d = np.nan_to_num(np.asarray(decided_at_close, float))
    tgt = np.zeros_like(d)
    tgt[1:] = d[:-1]
    return Signal(tgt, first_decision + 1)


def _first(mask) -> int:
    idx = np.flatnonzero(np.asarray(mask))
    return int(idx[0]) if len(idx) else len(mask)


# ---- Kalman ---------------------------------------------------------------------------------------------------------

def kalman_trend(close, q_over_r: float = 0.01, warmup: int = 60) -> Signal:
    """Long while the close is above the Kalman-filtered level of log price."""
    y = np.log(np.asarray(close, float))
    level, _ = kalman.local_level(y, q_over_r)
    d = (y > level).astype(float)
    d[:warmup] = 0
    return _to_bar(d, warmup)


def ema_trend(close, q_over_r: float = 0.01, warmup: int = 60) -> Signal:
    """The control: the same rule with an EMA of the span matching the filter's steady-state gain."""
    y = pd.Series(np.log(np.asarray(close, float)))
    ema = y.ewm(span=kalman.ema_span(q_over_r), adjust=False).mean().to_numpy()
    d = (y.to_numpy() > ema).astype(float)
    d[:warmup] = 0
    return _to_bar(d, warmup)


# ---- Hurst ----------------------------------------------------------------------------------------------------------

def hurst_regime(close, window: int = 128, band: float = 0.05) -> Signal:
    """Trend mode above 0.5+band (long if up over 20 days), reversion mode below 0.5-band (long if down over 5)."""
    c = np.asarray(close, float)
    r = np.r_[np.nan, np.diff(np.log(c))]
    h = np.full(len(c), np.nan)
    h[1:] = hurst.rolling(r[1:], window)
    up20 = np.r_[np.full(20, np.nan), c[20:] / c[:-20] - 1] > 0
    down5 = np.r_[np.full(5, np.nan), c[5:] / c[:-5] - 1] < 0
    d = np.where(h > 0.5 + band, up20, np.where(h < 0.5 - band, down5, False)).astype(float)
    d[np.isnan(h)] = 0
    return _to_bar(d, _first(~np.isnan(h)))


# ---- Shannon entropy ------------------------------------------------------------------------------------------------

def low_entropy(close, window: int = 60, pct: float = 50, history: int = 252) -> Signal:
    """1 while the entropy of recent up/down patterns is below its own trailing ``pct`` percentile, else 0."""
    c = np.asarray(close, float)
    r = np.r_[np.nan, np.diff(c) / c[:-1]]
    e = np.full(len(c), np.nan)
    e[1:] = entropy.rolling(r[1:], window)
    thr = pd.Series(e).rolling(history, min_periods=history).quantile(pct / 100).to_numpy()
    valid = ~np.isnan(thr)
    d = np.where(valid, e < thr, False).astype(float)
    return _to_bar(d, _first(valid))


def filtered(base: Signal, filt: Signal) -> Signal:
    """In the market only when the base rule is in and the filter is on."""
    return Signal(base.target * filt.target, max(base.first_valid, filt.first_valid))


def always_long(n: int) -> Signal:
    return Signal(np.ones(n), 0)


# ---- Ornstein-Uhlenbeck pairs ---------------------------------------------------------------------------------------

def ou_pair(close_a, close_b, lookback: int = 252, entry: float = 2.0, stop: float = 4.0,
            hl_range=(1.0, 60.0), hold_mult: float = 3.0) -> Signal:
    """Mean reversion of the log-price spread of A against B. Target columns: (weight in A, weight in B)."""
    la, lb = np.log(np.asarray(close_a, float)), np.log(np.asarray(close_b, float))
    n = len(la)
    z = np.full(n, np.nan)
    hl = np.full(n, np.nan)
    for t in range(lookback - 1, n):
        a, b = la[t - lookback + 1: t + 1], lb[t - lookback + 1: t + 1]
        ratio = np.polyfit(b, a, 1)[0]
        s = a - ratio * b
        sd = s.std()
        if sd > 0:
            z[t] = (s[-1] - s.mean()) / sd
        f = ou.fit(s)
        hl[t] = f["half_life"] if f["half_life"] is not None else np.nan
    side = np.zeros(n)            # decided at each close: +1 long A / short B, -1 the reverse
    cur, held, limit = 0, 0, 0
    for t in range(n):
        if np.isnan(z[t]):
            continue
        if cur != 0:
            held += 1
            crossed = (cur > 0 and z[t] >= 0) or (cur < 0 and z[t] <= 0)
            if crossed or held >= limit or abs(z[t]) > stop:
                cur = 0
        if cur == 0 and hl_range[0] <= hl[t] <= hl_range[1] and abs(z[t]) <= stop:
            if z[t] < -entry:
                cur, held, limit = 1, 0, int(np.ceil(hold_mult * hl[t]))
            elif z[t] > entry:
                cur, held, limit = -1, 0, int(np.ceil(hold_mult * hl[t]))
        side[t] = cur
    sig = _to_bar(side, _first(~np.isnan(z)))
    return Signal(np.c_[0.5 * sig.target, -0.5 * sig.target], sig.first_valid)


# ---- Hawkes ---------------------------------------------------------------------------------------------------------

def hawkes_calm(close, dates, k: float = 2.0, shock: float = -0.02, first_fit_year: int = 1994) -> Signal:
    """Long except while the Hawkes intensity of shock days is above k x its background rate.

    Parameters are refitted by maximum likelihood on every shock up to each 31 December and used for the next year.
    """
    c = np.asarray(close, float)
    dates = pd.DatetimeIndex(dates)
    r = np.r_[np.nan, c[1:] / c[:-1] - 1]
    ev = np.flatnonzero(r <= shock)
    years = dates.year.to_numpy()
    d = np.zeros(len(c))
    first = len(c)
    fits = {}
    for y in range(first_fit_year, years.max()):
        end = int(np.flatnonzero(years == y)[-1]) if np.any(years == y) else None
        nxt = np.flatnonzero(years == y + 1)
        if end is None or len(nxt) == 0:
            continue
        past = ev[ev <= end]
        p = hawkes.fit(past.astype(float), float(end + 1))
        fits[y + 1] = p
        lam = hawkes.intensity(ev, len(c), p["mu"], p["alpha"], p["beta"])
        d[nxt] = (lam[nxt] <= k * p["mu"]).astype(float)
        first = min(first, int(nxt[0]))
    sig = _to_bar(d, first)
    sig.fits = fits                       # kept for the README
    return sig
