#!/usr/bin/env python3
"""Episode 3: the death cross. Does it warn of a crash, and does selling on it work?

A death cross is the first close where the S&P 500's 50-day average is below its 200-day average. The claim: "it always happens
before a crash". The rules and settings were fixed before any run.

1. **Is the warning real?** Every cross since 1928: how many were followed by a crash (a close 20% lower within 252 trading days),
   how many bear markets had a cross on the way down, and how that compares with ordinary days, with days that were already down by the
   same amount, and with the same set of dates slid along history 10,000 times.
2. **Does selling work?** Own SPY while the 50-day is at or above the 200-day, T-bills otherwise, trading at the next open. The three
   stamps, plus a fair rival: a steady mix with the same average share in SPY, rebalanced monthly.

Data: Yahoo daily bars and FRED T-bills, free and keyless. Costs 2 bps a side. Taxes ignored.

    python episodes/ep03_death_cross/ep03.py            # everything; prints a summary, writes out/ep03/results.json
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # repo root, so this runs as a plain script

from baserate.framework import hold, verdict  # noqa: E402
from baserate.framework.robustness import split_point  # noqa: E402
from baserate.framework.sources import fred, yahoo  # noqa: E402

SEED, N, COST = 20261227, 10_000, 0.0002
END = "2026-12-24"                                             # the last close before the rules were fixed
DROPS, WINDOWS, NEXT = (0.10, 0.15, 0.20), (63, 126, 252), (21, 63, 126, 252)
PAIRS = ((50, 200), (20, 100), (50, 150), (50, 250), (100, 200), (1, 200))   # (1, 200): the price itself below its 200-day
VOO_FROM = "2010-09-09"


# ---- the signal ------------------------------------------------------------------------------------------------------

def bars(ticker: str) -> pd.DataFrame:
    b = yahoo.daily(ticker)
    if b.index[-1] < pd.Timestamp(END):
        raise ValueError(f"cached {ticker} prices stop on {b.index[-1].date()}; run scripts/fetch_data.py --refresh")
    return b.loc[:END]


def above(close: pd.Series, fast: int = 50, slow: int = 200) -> pd.Series:
    """1 where the fast average is at or above the slow one, 0 where it's below, NaN until both exist. Known at the close."""
    f, s = close.rolling(fast).mean(), close.rolling(slow).mean()
    return (f >= s).astype(float).where(s.notna())


def crosses(state: pd.Series) -> np.ndarray:
    """Positions of the death crosses: the first close below, after a close that wasn't."""
    a = state.to_numpy()
    return np.flatnonzero((a[1:] == 0) & (a[:-1] == 1)) + 1


# ---- part one: is the warning real? ----------------------------------------------------------------------------------

def worst_ahead(c: np.ndarray, w: int) -> np.ndarray:
    """Lowest close over the next ``w`` bars relative to today's close, minus 1. NaN without a full window ahead."""
    out = np.full(len(c), np.nan)
    if len(c) > w:
        out[:-w] = np.lib.stride_tricks.sliding_window_view(c[1:], w).min(1) / c[:-w] - 1
    return out


def bears(c: np.ndarray, drop: float = 0.20, to_new_high: bool = False) -> list[tuple[int, int, int]]:
    """(peak, first close down 20%, low) of every fall of ``drop`` or more. A bear market ends when the index has risen 20% from its
    low, the usual convention, or with ``to_new_high`` when it closes above the old peak."""
    out, peak, low, line, inside = [], 0, 0, 0, False
    for i in range(1, len(c)):
        if not inside:
            if c[i] >= c[peak]:
                peak = i
            elif c[i] <= c[peak] * (1 - drop):
                inside, low, line = True, i, i
        else:
            if c[i] < c[low]:
                low = i
            if c[i] > c[peak] if to_new_high else c[i] >= c[low] * (1 + drop):
                out.append((peak, line, low))
                inside, peak = False, i
    if inside:
        out.append((peak, line, low))
    return out


def warning(close: pd.Series, n: int = N, seed: int = SEED) -> dict:
    c, st = close.to_numpy(float), above(close)
    x, first = crosses(st), int(np.flatnonzero(st.notna())[0]) + 1        # first bar on which a cross could be seen
    rng, day = np.random.default_rng(seed), close.index
    high = close.rolling(252, min_periods=1).max().to_numpy()
    down = c / high - 1
    grid = {}
    for w in WINDOWS:
        ahead = worst_ahead(c, w)
        last = len(c) - w                                                  # bars [first, last) have a full window
        xs = x[x < last]
        for d in DROPS:
            hit = ahead <= -d
            pool = hit[first:last]
            m = len(pool)
            slid = np.array([pool[(xs - first + k) % m].sum() for k in rng.integers(1, m, n)])
            near = [hit[first:last][np.abs(down[first:last] - down[i]) <= 0.025].mean() for i in xs]
            grid[f"{d:.0%}/{w}"] = dict(crosses=len(xs), hits=int(hit[xs].sum()), rate=float(hit[xs].mean()), any_day=float(pool.mean()),
                                        already_down=float(np.mean(near)), slid_mean=float(slid.mean() / len(xs)),
                                        percentile=verdict.percentile_among(float(hit[xs].sum()), slid.astype(float)))
    a20 = worst_ahead(c, 252)
    listed = [dict(date=str(day[i].date()), worst_12m=None if np.isnan(a20[i]) else float(a20[i]), down_already=float(down[i]),
                   after_12m=float(c[i + 252] / c[i] - 1) if i + 252 < len(c) else None) for i in x]
    nxt = {}
    for w in NEXT:
        r = np.full(len(c), np.nan)
        r[:-w] = c[w:] / c[:-w] - 1
        a, b = r[x][~np.isnan(r[x])], r[first:][~np.isnan(r[first:])]
        nxt[str(w)] = dict(n=len(a), mean=float(a.mean()), median=float(np.median(a)), up=float((a > 0).mean()), any_mean=float(b.mean()),
                           any_median=float(np.median(b)), any_up=float((b > 0).mean()))
    back = {}
    for name, flag in (("rise of 20% ends it", False), ("new high ends it", True)):
        rows = []
        for p, line, low in bears(c, to_new_high=flag):
            if p < first:
                continue
            on_way = x[(x > p) & (x <= low)]
            i = on_way[0] if len(on_way) else None
            rows.append(dict(peak=str(day[p].date()), low=str(day[low].date()), fall=float(c[low] / c[p] - 1), down20=str(day[line].date()),
                             cross=str(day[i].date()) if i is not None else None, before_20=bool(i is not None and i < line),
                             in_force_at_20=bool(st.iloc[line] == 0),
                             fall_at_cross=float(c[i] / c[p] - 1) if i is not None else None,
                             share_done=float((c[i] / c[p] - 1) / (c[low] / c[p] - 1)) if i is not None else None,
                             crosses=int(len(on_way))))
        back[name] = rows
    inside = sum(any(p < i <= low for p, _, low in bears(c)) for i in x)
    return dict(first=str(day[first].date()), last=str(day[-1].date()), crosses=len(x), inside_a_bear=int(inside), grid=grid, listed=listed,
                next=nxt, bears=back)


# ---- part two: does selling work? ------------------------------------------------------------------------------------

def steady_mix(legs: hold.Legs, index: pd.DatetimeIndex, share: float, cost: float) -> np.ndarray:
    """Equity of a fixed share in the market, the rest in T-bills, set back to that share at the first open of each month."""
    month = index.to_period("M")
    new = np.r_[True, month[1:] != month[:-1]]
    gap, ses, cash = legs.gap[:, 0], legs.session[:, 0], legs.cash
    s, b, eq = 0.0, 1.0, np.empty(len(index))
    for t in range(len(index)):
        s *= 1 + gap[t]
        if new[t]:
            want = share * (s + b)
            b -= (want - s) + abs(want - s) * cost
            s = want
        s *= 1 + ses[t]
        b *= 1 + cash[t]
        eq[t] = s + b
    return eq


def sell_rule(trade: pd.DataFrame, state: pd.Series, cash: pd.Series, start: str | None = None, rival: np.ndarray | None = None,
              n: int = N, seed: int = SEED, at_close: bool = False) -> dict:
    """The rule on one market. ``state`` is known at each close; the position it calls for starts at the next bar's fill."""
    st = state.shift(1)
    begin = pd.Timestamp(start) if start else st.first_valid_index()
    ix = trade.index[trade.index >= begin]
    tgt = st.reindex(ix).to_numpy()
    if np.isnan(tgt).any():
        raise ValueError("a bar has no signal")
    o = trade["close"] if at_close else trade["open"]
    legs = hold.Legs(o.reindex(ix), trade["close"].reindex(ix), cash.reindex(ix))
    r, bh = hold.run(legs, tgt, COST), hold.run(legs, np.ones(len(ix)), COST)
    bench = bh.equity if rival is None else rival
    dbl, late = hold.run(legs, tgt, 2 * COST), hold.run(legs, tgt, COST, late=True)
    a = split_point(ix)
    seg = lambda e: (float(e[a - 1] - 1), float(e[-1] / e[a - 1] - 1))      # noqa: E731
    (s1, s2), (b1, b2) = seg(r.equity), seg(bench)
    tw = hold.twins(legs, tgt, COST, n=n, seed=seed)
    pct = verdict.percentile_among(r.total_return, tw)
    share = float(tgt.mean())
    mix = steady_mix(legs, ix, share, COST)
    yrs = len(ix) / 252
    cagr = lambda e: float(e[-1] ** (1 / yrs) - 1)                          # noqa: E731
    vol = lambda e: float(np.diff(np.log(np.r_[1.0, e])).std() * 252 ** .5)  # noqa: E731
    row = lambda e: dict(total=float(e[-1] - 1), cagr=cagr(e), worst=hold.max_drawdown(e), vol=vol(e))  # noqa: E731
    b = float(bench[-1] - 1)
    voo = dict(full=r.total_return > b, first_half=s1 > b1, second_half=s2 > b2, doubled=dbl.total_return > b, late=late.total_return > b)
    return dict(start=str(ix[0].date()), end=str(ix[-1].date()), bars=len(ix), split=str(ix[a].date()), sells=int(((tgt[1:] == 0) & (tgt[:-1] == 1)).sum()),
                in_market=share, rule=row(r.equity), hold=row(bench), mix=row(mix), halves=dict(rule=[s1, s2], hold=[b1, b2]),
                doubled=dbl.total_return, late=late.total_return, twins_median=float(np.median(tw)), percentile=pct,
                beats_chance=bool(pct >= 95), beats_real_world=bool(pct >= 97), beats_voo=all(voo.values()), voo_checks={k: bool(v) for k, v in voo.items()},
                beats_mix=bool(r.equity[-1] > mix[-1]))


def spy_then_voo(index: pd.DatetimeIndex, spy: pd.DataFrame, voo: pd.DataFrame) -> np.ndarray:
    """Buy and hold: SPY until VOO's first close, VOO from there. One purchase cost at the start."""
    s, v = spy["close"].reindex(index), voo["close"].reindex(index)
    g = (s / s.shift(1)).where(index <= pd.Timestamp(VOO_FROM), v / v.shift(1))
    g.iloc[0] = s.iloc[0] / spy["open"].reindex(index).iloc[0] * (1 - COST)
    return g.cumprod().to_numpy()


def long_cash(index: pd.DatetimeIndex) -> pd.Series:
    bills, notes = fred.series("TB3MS"), fred.series("M1329AUSM193NNBR")
    rate = pd.concat([notes[notes.index < bills.index[0]], bills])
    rate.index = rate.index.to_period("M") + 1                               # a month's rate is used the month after
    return pd.Series(rate.reindex(index.to_period("M")).to_numpy() / 100 / 252, index=index)


def job(name: str) -> tuple[str, dict]:
    kind, _, arg = name.partition(":")
    if kind == "warning":
        return name, warning(bars("^GSPC")["close"])
    if kind == "long":
        b = bars("^GSPC")
        cash = long_cash(b.index) if arg == "bills" else pd.Series(0.0, index=b.index)
        return name, sell_rule(b, above(b["close"]), cash, at_close=True)
    if kind == "market":
        b = bars(arg)
        return name, sell_rule(b, above(b["close"]), fred.dgs3mo_daily(b.index).shift(1).bfill())
    fast, slow = map(int, arg.split("/"))
    b, g = bars("SPY"), bars("^GSPC")["close"]
    ix = b.index[b.index >= "1993-02-01"]
    return name, sell_rule(b, above(g, fast, slow), fred.dgs3mo_daily(b.index).shift(1).bfill(), start="1993-02-01",
                           rival=spy_then_voo(ix, b, bars("VOO")))


JOBS = ["warning:"] + [f"spy:{a}/{b}" for a, b in PAIRS] + ["long:bills", "long:nothing"] + [f"market:{t}" for t in ("QQQ", "IWM", "EFA", "EWJ")]


def longer_windows(n: int = N, seed: int = SEED) -> list[dict]:
    """Added after the run: a 20% fall within 14, 18 and 24 months, because four crosses missed the 12-month line by a few weeks."""
    close = bars("^GSPC")["close"]
    c, st, rng, out = close.to_numpy(float), above(close), np.random.default_rng(seed), []
    x, first, down = crosses(st), int(np.flatnonzero(st.notna())[0]) + 1, c / close.rolling(252, min_periods=1).max().to_numpy() - 1
    for months in (12, 14, 18, 24):
        w = months * 21
        hit, last = worst_ahead(c, w) <= -0.20, len(c) - w
        pool, xs = hit[first:last], x[x < last]
        slid = np.array([pool[(xs - first + k) % len(pool)].sum() for k in rng.integers(1, len(pool), n)])
        near = [pool[np.abs(down[first:last] - down[i]) <= 0.025].mean() for i in xs]
        out.append(dict(months=months, crosses=len(xs), hits=int(hit[xs].sum()), rate=float(hit[xs].mean()), any_day=float(pool.mean()),
                        already_down=float(np.mean(near)), percentile=verdict.percentile_among(float(hit[xs].sum()), slid.astype(float))))
    return out


def sales() -> dict:
    """Added after the run: each SPY sale on its own, and both accounts through time ($10,000 at the start)."""
    b, g = bars("SPY"), bars("^GSPC")["close"]
    held = above(g).shift(1).reindex(b.index).loc["1993-02-01":]
    b = b.loc[held.index]
    cash, t = fred.dgs3mo_daily(b.index).shift(1).bfill(), held.to_numpy()
    out, back = np.flatnonzero(np.diff(t) == -1) + 1, np.flatnonzero(np.diff(t) == 1) + 1
    rows = []
    for i in out:
        j = next((k for k in back if k > i), None)
        end = b["open"].iloc[j] if j is not None else b["close"].iloc[-1]
        rows.append(dict(sold=str(b.index[i].date()), bought=str(b.index[j].date()) if j is not None else None,
                         spy=float(end / b["open"].iloc[i] - 1), cash=float(np.prod(1 + cash.iloc[i:j]) - 1)))
    legs, a = hold.Legs(b["open"], b["close"], cash), split_point(b.index)
    rule, stay = hold.run(legs, t, COST).equity, hold.run(legs, np.ones(len(t)), COST).equity
    return dict(note="found after the test", sales=rows, bought_back_higher=sum(r["spy"] > 0 for r in rows), halfway=str(b.index[a - 1].date()),
                rule_halfway=float(rule[a - 1] * 10_000), hold_halfway=float(stay[a - 1] * 10_000))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ep03", description="The death cross: does it warn of a crash, and does selling on it work?")
    ap.add_argument("what", nargs="?", choices=["run"], default="run")
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args(argv)
    # On a first run the prices download here, once, before the workers start: two workers must never write the same file.
    for t in ("^GSPC", "SPY", "VOO", "QQQ", "IWM", "EFA", "EWJ"):
        bars(t)
    fred.series("TB3MS"), fred.series("M1329AUSM193NNBR"), fred.dgs3mo_daily(bars("SPY").index)
    with ProcessPoolExecutor(a.workers) as ex:
        res = dict(ex.map(job, JOBS))
    out = Path(__file__).resolve().parents[2] / "out" / "ep03"
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(dict(seed=SEED, twins=N, cost=COST, end=END, results=res), indent=1))
    (out / "extras.json").write_text(json.dumps(dict(sales(), longer_windows=longer_windows()), indent=1))
    w = res["warning:"]
    print(f"{w['crosses']} crosses, {w['first']} to {w['last']}; {w['inside_a_bear']} inside a bear market")
    print("fall/window  crosses hits  rate  any day  already down  percentile")
    for k, g in w["grid"].items():
        print(f"{k:>9} {g['crosses']:8d} {g['hits']:4d} {g['rate']:6.0%} {g['any_day']:7.0%} {g['already_down']:10.0%} {g['percentile']:12.1f}")
    for k, v in w["next"].items():
        print(f"next {k:>3} days: mean {v['mean']:+.1%} median {v['median']:+.1%} up {v['up']:.0%} | any day {v['any_mean']:+.1%} {v['any_median']:+.1%} {v['any_up']:.0%}")
    for name, rows in w["bears"].items():
        c = [r for r in rows if r["cross"]]
        print(f"bears ({name}): {len(rows)}, cross on the way down {len(c)}, before the 20% line {sum(r['before_20'] for r in rows)}, "
              f"median share of the fall already done {np.median([r['share_done'] for r in c]):.0%}")
    print("\nrule              from        sells  in mkt   rule total  hold total   mix total  | worst rule/hold/mix | pct  chance VOO odds mix")
    for k, r in res.items():
        if k != "warning:":
            print(f"{k:16s} {r['start']} {r['sells']:4d} {r['in_market']:7.0%} {r['rule']['total']:11.0%} {r['hold']['total']:11.0%} {r['mix']['total']:11.0%}  | "
                  f"{r['rule']['worst']:.0%} {r['hold']['worst']:.0%} {r['mix']['worst']:.0%} | {r['percentile']:5.1f} {r['beats_chance']!s:>5} {r['beats_voo']!s:>5} {r['beats_real_world']!s:>5} {r['beats_mix']!s:>5}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
