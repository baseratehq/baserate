"""baserate.framework.engine — one vectorised daily engine for a strategy and all of its random twins.

Every path (path 0 is usually the strategy, the rest its twins) runs through the same loop with the same exit
rules, costs and cash yield, so only the entries can differ. One position per path at a time.

Fill rules, in the order they are checked on every bar a position is open:

1. the bar **opens through the stop**   -> exit at the open (worse than the stop)
2. the bar **opens through the target** -> exit at the open
3. the bar's range touches the **stop**   -> exit at the stop
4. the bar's range touches the **target** -> exit at the target
   (if one bar touches both, the stop is assumed to have hit first — the pessimistic reading)
5. the position has been held ``max_hold`` bars -> exit at the close

Entries fill at the open of the bar they are signalled on (the signal was formed from data through the prior
close). The entry bar's own high and low count. Short positions mirror every rule.

With ``late=True`` (the one-bar-late robustness check) an exit triggered on bar t fills at the **open of t+1**
instead; the strategy's entry signals are delayed by the caller.

The arithmetic deliberately matches Episode 0's original simulation operation for operation, so the Episode 0
port reproduces it bit for bit (tests/test_framework_regression_ep00.py).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from .. import execution
from .data import MarketData
from .strategy import CostSpec, ExitSpec

EXIT_STOP, EXIT_TARGET, EXIT_TIME = 0, 1, 2

EntryFn = Callable[[int, np.ndarray], np.ndarray]
"""entries(t, flat) -> int8 array of sides (+1 long, -1 short, 0 none) for every path; only read where flat."""


@dataclass
class EngineResult:
    final: np.ndarray          # equity multiple at the last bar (open positions marked to market)
    mdd: np.ndarray            # max drawdown of each path's daily equity, as a negative fraction
    trades: np.ndarray         # closed trades per path
    wins: np.ndarray           # closed trades with a positive net return
    entries: np.ndarray        # entries per path (including a position still open at the end)
    long_entries: np.ndarray   # of which long
    flat_bars: np.ndarray      # bars on which the path started flat
    tr_ret: np.ndarray         # net return of each closed trade (float32), in exit order
    tr_code: np.ndarray        # EXIT_STOP / EXIT_TARGET / EXIT_TIME (int8)
    tr_path: np.ndarray        # path of each closed trade (int32)
    tr_side: np.ndarray        # +1 / -1 (int8)
    tr_hold: np.ndarray        # bars held, entry bar included (int16)
    month_end: np.ndarray      # bar index of each month end
    mon: np.ndarray            # equity at each month end, (paths, months) float32
    curve_days: np.ndarray     # bar indices of the sampled curves
    curves: np.ndarray | None  # equity at curve_days, (paths, len) float32, if requested
    daily: dict                # {path: daily equity float64} for requested paths
    pct_in_market: float       # share of path-bars spent in a position

    def trade_mask(self, path: int) -> np.ndarray:
        return self.tr_path == path


def _cost_fn(md: MarketData, costs: CostSpec | float) -> Callable[[int, np.ndarray, np.ndarray], np.ndarray | float]:
    """Return cost(t, eq, mask) -> per-side cost fraction for the paths in ``mask``.

    A plain float means a flat per-side fraction (Episode 0's form, kept as a scalar so its arithmetic is
    reproduced exactly)."""
    if not isinstance(costs, CostSpec):
        frac = float(costs)
        return lambda t, eq, mask: frac
    flat = costs.flat_bps_per_side / 1e4 * costs.multiplier
    if not costs.use_model:
        return lambda t, eq, mask: flat
    spread = md.half_spread_bps()
    k = execution.IMPACT_K
    acct = costs.account_size

    def f(t, eq, mask):
        part = np.minimum(acct * eq[mask] / max(md.adv[t], 1.0), execution.MAX_PARTICIPATION)
        sigma = md.prev_range[t] if np.isfinite(md.prev_range[t]) else 0.0
        model = (spread[t] + 1e4 * k * sigma * np.sqrt(part)) / 1e4 * costs.multiplier
        return np.maximum(flat, model)
    return f


def run(md: MarketData, n_paths: int, entries: EntryFn, exits: ExitSpec, costs: CostSpec | float,
        late: bool = False, record_daily: tuple[int, ...] = (0,), curve_step: int | None = None) -> EngineResult:
    o, h, l, c, atr, cash = md.o, md.h, md.l, md.c, md.atr, md.cash
    T, n = len(md), n_paths
    idx = md.index
    cost = _cost_fn(md, costs)

    pos = np.zeros(n, bool); side = np.zeros(n, np.int8)
    entry = np.zeros(n); stop = np.zeros(n); tgt = np.zeros(n)
    held = np.zeros(n, int); ceq = np.ones(n); eq = np.ones(n); pre = np.ones(n)
    peak = np.ones(n); mdd = np.zeros(n)
    wins = np.zeros(n, int); trades = np.zeros(n, int); n_entries = np.zeros(n, int); flat_bars = np.zeros(n, int)
    n_long = np.zeros(n, int)
    pending = np.zeros(n, bool)                                     # late mode: exit at the next open
    pend_code = np.zeros(n, np.int8)
    out_ret, out_code, out_path, out_side, out_hold = [], [], [], [], []
    month_end = np.r_[np.where(idx.month[1:] != idx.month[:-1])[0], T - 1]
    me_set = {int(t): j for j, t in enumerate(month_end)}
    mon = np.zeros((n, len(month_end)), np.float32)
    curve_days = np.array(sorted(set(range(0, T, curve_step)) | {T - 1})) if curve_step else np.array([], int)
    cd_map = {int(d): j for j, d in enumerate(curve_days)}
    curves = np.zeros((n, len(curve_days)), np.float32) if curve_step else None
    daily = {p: np.empty(T) for p in record_daily}
    in_mkt = 0
    k_stop = exits.stop; k_tgt = exits.target; max_hold = exits.max_hold

    for t in range(T):
        flat = ~pos
        flat_bars += flat
        want = entries(t, flat)
        enter = flat & (want != 0)
        sit = flat & ~enter
        eq[sit] *= 1 + cash[t]
        if enter.any():
            s = want[enter].astype(np.int8)
            pre[enter] = eq[enter]
            entry[enter] = o[t]
            stop[enter] = (o[t] - s * k_stop.distance(o[t], atr[t])) if k_stop else np.where(s > 0, -np.inf, np.inf)
            tgt[enter] = (o[t] + s * k_tgt.distance(o[t], atr[t])) if k_tgt else np.where(s > 0, np.inf, -np.inf)
            ceq[enter] = eq[enter] * (1 - cost(t, eq, enter))
            side[enter] = s; held[enter] = 0; pos[enter] = True; n_entries += enter; n_long += enter & (want > 0)
        inp = pos.copy()
        held[inp] += 1
        in_mkt += inp.sum()
        lg = side > 0
        ex = np.full(n, np.nan)
        code = np.zeros(n, np.int8)
        if late:
            # exits triggered on the previous bar fill at this bar's open, before anything else
            go = inp & pending
            ex[go] = o[t]; code[go] = pend_code[go]
            live = inp & ~pending
        else:
            go = np.zeros(n, bool)
            live = inp
        gap_s = live & np.where(lg, o[t] <= stop, o[t] >= stop)
        gap_t = live & ~gap_s & np.where(lg, o[t] >= tgt, o[t] <= tgt)
        hit_s = live & ~gap_s & ~gap_t & np.where(lg, l[t] <= stop, h[t] >= stop)
        hit_t = live & ~gap_s & ~gap_t & ~hit_s & np.where(lg, h[t] >= tgt, l[t] <= tgt)
        time_x = (live & ~gap_s & ~gap_t & ~hit_s & ~hit_t & (held >= max_hold)) if max_hold else np.zeros(n, bool)
        trig = gap_s | gap_t | hit_s | hit_t | time_x
        trig_code = np.where(hit_t | gap_t, EXIT_TARGET, np.where(time_x, EXIT_TIME, EXIT_STOP)).astype(np.int8)
        if late:
            pending[trig] = True; pend_code[trig] = trig_code[trig]
            out = go
        else:
            ex[gap_s | gap_t] = o[t]
            ex[hit_s] = stop[hit_s]; ex[hit_t] = tgt[hit_t]; ex[time_x] = c[t]
            code = trig_code
            out = trig
        stay = inp & ~out
        eq[stay] = np.where(lg[stay], ceq[stay] * c[t] / entry[stay], ceq[stay] * (2 - c[t] / entry[stay]))
        if out.any():
            gross = np.where(lg[out], ceq[out] * ex[out] / entry[out], ceq[out] * (2 - ex[out] / entry[out]))
            ceq[out] = gross * (1 - cost(t, eq, out))
            eq[out] = ceq[out]
            r = eq[out] / pre[out] - 1
            out_ret.append(r.astype(np.float32)); out_code.append(code[out])
            out_path.append(np.nonzero(out)[0].astype(np.int32)); out_side.append(side[out].copy())
            out_hold.append(held[out].astype(np.int16))
            trades[out] += 1; wins[out] += (r > 0)
            pos[out] = False; pending[out] = False
        peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq / peak - 1)
        if t in me_set: mon[:, me_set[t]] = eq
        if curve_step and t in cd_map: curves[:, cd_map[t]] = eq
        for p in daily: daily[p][t] = eq[p]

    cat = lambda xs, dt: np.concatenate(xs).astype(dt) if xs else np.zeros(0, dt)
    return EngineResult(final=eq, mdd=mdd, trades=trades, wins=wins, entries=n_entries, long_entries=n_long, flat_bars=flat_bars,
                        tr_ret=cat(out_ret, np.float32), tr_code=cat(out_code, np.int8),
                        tr_path=cat(out_path, np.int32), tr_side=cat(out_side, np.int8),
                        tr_hold=cat(out_hold, np.int16), month_end=month_end, mon=mon, curve_days=curve_days,
                        curves=curves, daily=daily, pct_in_market=in_mkt / (n * T))
