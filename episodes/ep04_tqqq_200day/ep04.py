#!/usr/bin/env python3
"""Episode 4: the TQQQ 200-day rule. Own the 3x Nasdaq fund above the 200-day average, T-bills below. Is the average doing the work?

The rules, settings, model limits and predictions were fixed before any run.

* **Signal:** the Nasdaq 100 index's close at or above its 200-day average, known at the close, traded at the next open.
* **Before the fund existed** (February 11, 2010): a model, three times QQQ's move each day, less borrowing and fees. It has to match the real
  fund afterwards within limits set in advance, or the headline becomes the real fund alone.
* **Chance:** 10,000 random timers with the same stretches in and out, in a random order.
* **Rivals:** an S&P 500 fund (the stamp), holding TQQQ, holding QQQ, and a steady mix with the same average share in TQQQ.

Data: Yahoo daily bars and FRED T-bills, free and keyless. Costs 2 bps a side. Taxes ignored.

    python episodes/ep04_tqqq_200day/ep04.py            # everything; prints a summary, writes out/ep04/results.json
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "episodes" / "ep03_death_cross")]    # the selling rule, the steady mix and the S&P fund are Episode 3's

from baserate.framework import hold  # noqa: E402
from baserate.framework.sources import fred  # noqa: E402
from ep03 import COST, END, above, bars, sell_rule, spy_then_voo, steady_mix  # noqa: E402

SEED, N, STAKE = 20261228, 10_000, 10_000
START, DAYS = "1999-03-11", 200
SPREAD, FEE = 0.004, 0.0095                                    # borrowing above T-bills, and the yearly fee: our assumptions, set in advance
MIN_CORR, MAX_GAP = 0.99, 0.01                                 # the model's pass marks against the real fund
AVERAGES, SPREADS = (50, 100, 150, 250, 300), (0.0, 0.01)
TICKERS = ("TQQQ", "QQQ", "^NDX", "SPY", "VOO", "SSO", "^GSPC")


def bills(index: pd.DatetimeIndex) -> pd.Series:
    """Daily T-bill yield, the day before's."""
    return fred.dgs3mo_daily(index).shift(1).bfill()


def model_fund(b: pd.DataFrame, cash: pd.Series, times: float, spread: float = SPREAD, fee: float = FEE) -> pd.DataFrame:
    """Opens and closes of a fund that makes ``times`` the day's move, close to close, and pays for the money it borrows."""
    prev = b["close"].shift(1)
    prev.iloc[0] = b["open"].iloc[0]
    drag = (times - 1) * (cash + spread / 252) + fee / 252
    close = (1 + times * (b["close"] / prev - 1) - drag).cumprod()
    start = close.shift(1).fillna(1.0)
    return pd.DataFrame(dict(open=start * (1 + times * (b["open"] / prev - 1)), close=close))


def splice(model: pd.DataFrame, real: pd.DataFrame) -> pd.DataFrame:
    """The model up to and including the fund's first day, the real fund from the next day on."""
    d = real.index[0]
    k = real["close"].iloc[0] / model["close"].loc[d]
    return pd.concat([model.loc[:d] * k, real[["open", "close"]].iloc[1:]])


def fit(model: pd.DataFrame, real: pd.DataFrame) -> dict:
    """How closely the model tracks the real fund, on the days both exist."""
    m, r = (x["close"].reindex(real.index).pct_change().dropna() for x in (model, real))
    yearly = lambda x: float((1 + x).prod() ** (252 / len(x)) - 1)          # noqa: E731
    corr, gap = float(np.corrcoef(m, r)[0, 1]), yearly(m) - yearly(r)
    return dict(days=len(r), correlation=corr, model_yearly=yearly(m), real_yearly=yearly(r), gap=gap, passes=bool(corr >= MIN_CORR and abs(gap) <= MAX_GAP))


def fund(base: str, real: str, times: float, spread: float = SPREAD) -> tuple[pd.DataFrame, dict]:
    """The model, then the real fund. If the model with our own borrowing cost misses its marks, the real fund alone. The two other borrowing
    costs are there to show how much that assumption matters, so they are always spliced."""
    b, r = bars(base), bars(real)
    m = model_fund(b, bills(b.index), times, spread)
    f = fit(m, r)
    return (splice(m, r) if f["passes"] or spread != SPREAD else r[["open", "close"]]), f


def ride(eq: np.ndarray, index: pd.DatetimeIndex) -> dict:
    """What it was like to own: the worst fall, what the stake was worth at that low, and the longest wait for a new high."""
    e = np.r_[1.0, eq]
    days = index[:1].append(index)
    peak = np.maximum.accumulate(e)
    low = int(np.argmin(e / peak - 1))
    highs = np.flatnonzero(e >= peak)
    ends = np.r_[highs[1:], len(e) - 1]
    k = int(np.argmax((days[ends] - days[highs]).days))
    return dict(ends=float(eq[-1] * STAKE), yearly=float(eq[-1] ** (252 / len(eq)) - 1), worst=float(e[low] / peak[low] - 1), at_low=float(e[low] * STAKE),
                peak_before=float(peak[low] * STAKE), low_date=str(days[low].date()), wait_years=float((days[ends[k]] - days[highs[k]]).days / 365.25),
                wait_from=str(days[highs[k]].date()), wait_to=str(days[ends[k]].date()), recovered=bool(e[ends[k]] >= e[highs[k]]))


def paths(spread: float = SPREAD) -> dict[str, pd.Series]:
    """Every account, $1 at the first open."""
    f, _ = fund("QQQ", "TQQQ", 3, spread)
    ix = f.index[f.index >= START]
    st = above(bars("^NDX")["close"], 1, DAYS).shift(1).reindex(ix).to_numpy()
    cash = bills(f.index).reindex(ix)
    legs = hold.Legs(f["open"].reindex(ix), f["close"].reindex(ix), cash)
    q = bars("QQQ").reindex(ix)
    out = dict(rule=hold.run(legs, st, COST).equity, tqqq=hold.run(legs, np.ones(len(ix)), COST).equity,
               qqq=hold.run(hold.Legs(q["open"], q["close"], cash), np.ones(len(ix)), COST).equity,
               sp500=spy_then_voo(ix, bars("SPY"), bars("VOO")), mix=steady_mix(legs, ix, float(st.mean()), COST))
    return {k: pd.Series(v, index=ix) for k, v in out.items()}


def start_months(p: dict[str, pd.Series], years: int = 5) -> dict:
    """The same accounts begun at every month's first open, with at least ``years`` to run."""
    ix = p["rule"].index
    m = ix.to_period("M")
    first = np.flatnonzero(np.r_[True, m[1:] != m[:-1]])
    first = first[ix[first] <= ix[-1] - pd.DateOffset(years=years)]
    grow = {k: v.iloc[-1] / np.r_[1.0, v.to_numpy()][first] for k, v in p.items()}
    return dict(months=len(first), first=str(ix[first[0]].date()), last=str(ix[first[-1]].date()),
                beats={k: float(np.mean(grow["rule"] > grow[k])) for k in ("sp500", "qqq", "tqqq", "mix")},
                worst_start=str(ix[first[int(np.argmin(grow["rule"] / grow["sp500"]))]].date()), lost_money=float(np.mean(grow["rule"] < 1)))


def job(name: str) -> tuple[str, dict]:
    kind, _, arg = name.partition(":")
    if kind in ("average", "spread"):
        days, spread = (int(arg), SPREAD) if kind == "average" else (DAYS, float(arg))
        f, ok = fund("QQQ", "TQQQ", 3, spread)
        ix = f.index[f.index >= START]
        r = sell_rule(f, above(bars("^NDX")["close"], 1, days), bills(f.index), start=str(ix[0].date()), rival=spy_then_voo(ix, bars("SPY"), bars("VOO")), n=N, seed=SEED)
        return name, dict(r, fit=ok)
    if kind == "real":
        f = bars("TQQQ")
        return name, sell_rule(f, above(bars("^NDX")["close"], 1, DAYS), bills(f.index), start=str(f.index[0].date()),
                               rival=spy_then_voo(f.index, bars("SPY"), bars("VOO")), n=N, seed=SEED)
    if kind == "paper":
        f, ok = fund("SPY", "SSO", 2)
        ix = f.index[f.index >= "1993-02-01"]
        r = sell_rule(f, above(bars("^GSPC")["close"], 1, DAYS), bills(f.index), start=str(ix[0].date()), rival=spy_then_voo(ix, bars("SPY"), bars("VOO")), n=N, seed=SEED)
        return name, dict(r, fit=ok)
    b, g = bars("^NDX"), bars("^GSPC")                          # 1986: the index itself, no dividends on either side
    st = above(b["close"], 1, DAYS)
    f = model_fund(b, bills(b.index), 3)
    ix = f.index[f.index >= st.shift(1).first_valid_index()]
    s = g.reindex(ix)
    rival = (s["close"] / s["open"].iloc[0] * (1 - COST)).to_numpy()
    return name, sell_rule(f, st, bills(f.index), start=str(ix[0].date()), rival=rival, n=N, seed=SEED)


JOBS = [f"average:{DAYS}"] + [f"average:{d}" for d in AVERAGES] + ["real:", "paper:", "index1986:"] + [f"spread:{s}" for s in SPREADS]


def extras() -> dict:
    """Added after the run: the accounts on chosen days, every sale on its own, and how the random timers spread out."""
    f, _ = fund("QQQ", "TQQQ", 3)
    p = paths()
    ix, out = p["rule"].index, {}
    signal = above(bars("^NDX")["close"], 1, DAYS).shift(1)
    t, o = signal.reindex(ix).to_numpy(), f["open"].reindex(ix)
    sold, back = np.flatnonzero(np.diff(t) == -1) + 1, np.flatnonzero(np.diff(t) == 1) + 1
    rows = []
    for i in sold:
        j = next((int(k) for k in back if k > i), None)
        end = o.iloc[j] if j is not None else f["close"].iloc[-1]
        rows.append(dict(sold=str(ix[i].date()), bought=str(ix[j].date()) if j is not None else None, days_out=int((j if j is not None else len(ix)) - i),
                         fund=float(end / o.iloc[i] - 1), account=float(p["rule"].iloc[i] * STAKE)))
    for name, b in (("since_1999", f.loc[ix]), ("real_fund", bars("TQQQ"))):
        legs, held = hold.Legs(b["open"], b["close"], bills(f.index).reindex(b.index) if name == "since_1999" else bills(b.index)), signal.reindex(b.index).to_numpy()
        rule, stay = (hold.run(legs, x, COST).equity for x in (held, np.ones(len(b))))
        timers = np.sort(hold.twins(legs, held, COST, N, SEED) + 1) * STAKE
        out[name] = dict(rule=ride(rule, b.index), hold=ride(stay, b.index), timers_ahead=int((timers >= rule[-1] * STAKE).sum()), timers_middle=float(np.median(timers)),
                         timers_below_stake=float((timers < STAKE).mean()), timers=[round(float(x)) for x in timers[N // 200::N // 100]])
    days = ("1999-12-31", "2000-03-27", "2000-12-29", "2002-12-31", "2009-12-31", "2013-01-31", "2019-12-31", "2021-12-31", "2022-12-30", END)
    return dict(note="found after the test", dollars={d: {k: float(v[:d].iloc[-1] * STAKE) for k, v in p.items()} for d in days}, sales=rows,
                bought_back_higher=sum(r["fund"] > 0 for r in rows), out_a_week_or_less=sum(r["days_out"] <= 5 for r in rows), **out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ep04", description="The TQQQ 200-day rule against 10,000 random timers")
    ap.add_argument("what", nargs="?", choices=["run"], default="run")
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args(argv)
    for t in TICKERS:                                          # download once, before the workers start
        bars(t)
    fred.dgs3mo_daily(bars("QQQ").index)
    with ProcessPoolExecutor(a.workers) as ex:
        res = dict(ex.map(job, JOBS))
    p = paths()
    rides = {k: ride(v.to_numpy(), v.index) for k, v in p.items()}
    months = start_months(p)
    out = ROOT / "out" / "ep04"
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(dict(seed=SEED, twins=N, cost=COST, end=END, results=res, rides=rides, start_months=months), indent=1))
    (out / "extras.json").write_text(json.dumps(extras(), indent=1))
    f = res[f"average:{DAYS}"]["fit"]
    print(f"model against the real fund, {f['days']} days: correlation {f['correlation']:.4f}, yearly {f['model_yearly']:.1%} against {f['real_yearly']:.1%}: "
          f"{'PASS' if f['passes'] else 'FAIL, real fund only'}")
    print("\n$10,000              ends with   a year  worst fall     at the low  longest wait")
    for k, r in rides.items():
        print(f"{k:12s} {r['ends']:17,.0f} {r['yearly']:8.1%} {r['worst']:10.1%} {r['at_low']:14,.0f}  {r['wait_years']:5.1f} years from {r['wait_from']}{'' if r['recovered'] else ' (still waiting)'}")
    print(f"\nstart months: {months['months']}, rule ahead of " + ", ".join(f"{k} {v:.0%}" for k, v in months["beats"].items()))
    print("\nversion           from        sells  in    rule total     S&P total     mix total | worst | pct  chance VOO odds mix | VOO checks")
    for k, r in res.items():
        print(f"{k:17s} {r['start']} {r['sells']:4d} {r['in_market']:4.0%} {r['rule']['total']:12.0%} {r['hold']['total']:12.0%} {r['mix']['total']:12.0%} | {r['rule']['worst']:.0%} | "
              f"{r['percentile']:5.1f} {r['beats_chance']!s:>5} {r['beats_voo']!s:>5} {r['beats_real_world']!s:>5} {r['beats_mix']!s:>5} | {' '.join(k2 for k2, v in r['voo_checks'].items() if not v) or 'all pass'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
