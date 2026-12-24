#!/usr/bin/env python3
"""Episode 2: dollar-cost averaging vs lump sum. What does easing in cost, and can you buy the same safety cheaper?

You have a pile of cash. Put it all in today, spread it over a year, or wait for a dip? Each plan starts with the same
money in every possible month and is marked on the day the plan ends, when all of them are fully invested. The rules and
settings were fixed before any run.

1. **Beats chance / real-world odds** (dip buying only): the rule's timing against 10,000 scrambled markets, the same days in a
   different order with the whole rule run again (95th and 97th percentile). DCA makes no prediction, so it gets no stamp here:
   put each part in on a random month instead and the average is the same, by arithmetic (``tests/test_plans.py`` shows it).
2. **Beats the lump sum** ("beats VOO" on SPY): a higher average ending value in the full window, in both halves of the start
   months, with costs doubled, and with every purchase a day late.
3. **The fair rival:** a steady mix holding DCA's own average share of stocks from day one, the rest in T-bills.

Data: Yahoo daily bars (split- and dividend-adjusted) and FRED T-bills, free and keyless. Costs 2 bps a side.

    python -m baserate.framework run ep02 calibrate     # the dip test on made-up prices with no signal (a few minutes)
    python -m baserate.framework run ep02 run           # every plan, setting and market, plus the check back to 1928
    python -m baserate.framework run ep02 extras        # ties, and how often luck gives this many passes (added after the run)
"""
from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # repo root, so this runs as a plain script

from baserate.framework import data as fdata  # noqa: E402
from baserate.framework import plans, results, verdict  # noqa: E402
from baserate.framework.robustness import Check  # noqa: E402
from baserate.framework.sources import fred, yahoo  # noqa: E402

SEED, N_TWINS, N_BOOT, COST = 20261213, 10_000, 10_000, 0.0002
END = "2026-12-11"                                             # pinned: later bars can't move the episode's numbers
STAKE = 12_000
FIRST = {"SPY": "1993-02", "QQQ": "1999-04", "IWM": "2000-06", "TLT": "2002-08", "GLD": "2004-12",
         "EWJ": "1996-04", "EFA": "2001-09"}                   # each fund's first full month
DCA_MONTHS, DIPS, WEEK, MONTHS = (3, 6, 12, 24), (0.05, 0.10, 0.20), 5, 12
NO_PREDICTION = "MAKES NO PREDICTION"


# ---- markets ---------------------------------------------------------------------------------------------------------

def _bars(ticker: str) -> pd.DataFrame:
    bars = yahoo.daily(ticker)
    if bars.index[-1] < pd.Timestamp(END):                     # an old download would quietly shorten the test
        raise ValueError(f"cached {ticker} prices stop on {bars.index[-1].date()}; run scripts/fetch_data.py --refresh")
    return bars.loc[:END]


def fund(ticker: str) -> plans.Market:
    bars = _bars(ticker)
    cash = fred.dgs3mo_daily(bars.index).shift(1).bfill()      # the prior day's quote
    return plans.Market(bars.index, bars["open"], bars["close"], cash)


def index_since_1928() -> plans.Market:
    """S&P 500 index, prices only (no dividends). Fills at the close: early opening prices aren't reliable."""
    c = _bars("^GSPC")["close"]
    bills, notes = fred.series("TB3MS"), fred.series("M1329AUSM193NNBR")
    rate = pd.concat([notes[notes.index < bills.index[0]], bills])
    rate.index = rate.index.to_period("M") + 1                 # a month's rate is used the month after
    cash = rate.reindex(c.index.to_period("M")).to_numpy() / 100 / 252
    if np.isnan(cash).any():
        raise ValueError("a month has no T-bill rate")
    return plans.Market(c.index, c, c, cash)


# ---- one plan against the lump sum -----------------------------------------------------------------------------------

def ahead(v: np.ndarray, other: np.ndarray) -> np.ndarray:
    """Strictly ahead. Buying on day one is a tie with the lump sum, and rounding in the last digit must not break it."""
    return v > other * (1 + 1e-12)


def describe(v: np.ndarray, lump: np.ndarray, cash: np.ndarray, drops: np.ndarray, starts: pd.DatetimeIndex) -> dict:
    gap = v - lump
    w = int(np.argmin(v))
    share, avg = ahead(v, lump).astype(float), gap * STAKE
    return dict(
        average_end=v.mean() * STAKE, median_end=np.median(v) * STAKE, spread_sd=v.std(ddof=1) * STAKE,
        p5=np.percentile(v, 5) * STAKE, p95=np.percentile(v, 95) * STAKE,
        average_of_worst_5pct=np.sort(v)[: max(1, round(len(v) * .05))].mean() * STAKE,
        worst_end=v[w] * STAKE, worst_start=str(starts[w].date()),
        beats_lump_share=share.mean(), ties_lump_share=(~ahead(v, lump) & ~ahead(lump, v)).mean(), beats_lump_range=plans.bootstrap_ranges(share, N_BOOT, SEED),
        average_gap=avg.mean(), average_gap_range=plans.bootstrap_ranges(avg, N_BOOT, SEED), median_gap=np.median(avg),
        beats_cash_share=(v > cash).mean(), average_drop=drops.mean(), worst_drop=drops.min())


def lump_checks(v, dbl, late, lump, lump_dbl) -> list[Check]:
    h = len(v) // 2
    return [Check("full window", v.mean(), lump.mean()),
            Check("first half", v[:h].mean(), lump[:h].mean()), Check("second half", v[h:].mean(), lump[h:].mean()),
            Check("costs doubled", dbl.mean(), lump_dbl.mean()), Check("one day late", late.mean(), lump.mean())]


def run_market(m: plans.Market, first: str | None, n_twins: int) -> dict:
    out = {}
    for months in DCA_MONTHS:
        s = plans.month_starts(m.index, months, first)
        lump, lump2 = plans.lump(m, s, COST), plans.lump(m, s, 2 * COST)
        cash, at = plans.stay_in_cash(m, s), m.index[s.i]
        idle = m.without_interest()
        all_in = plans.worst_drops(m, s, [np.array([i]) for i in s.i], COST)
        block = dict(starts=len(s.i), first_start=str(at[0].date()), last_start=str(at[-1].date()),
                     separate_periods=round(len(s.i) / months, 1),
                     lump=describe(lump, lump, cash, all_in, at),
                     cash_average_end=cash.mean() * STAKE, plans={})
        for k in ("beats_lump_share", "beats_lump_range", "ties_lump_share"):
            block["lump"].pop(k)
        ways = [("monthly", None)] + ([("weekly", WEEK)] if months == MONTHS else [])
        for label, every in ways:
            v = plans.dca(m, s, COST, every)
            ck = lump_checks(v, plans.dca(m, s, 2 * COST, every), plans.dca(m, s, COST, every, late=1), lump, lump2)
            bars = plans.dca_bars(s, every)
            r = describe(v, lump, cash, plans.worst_drops(m, s, bars, COST), at)
            share = plans.average_share(np.mean([len(b) for b in bars]))
            mix = plans.steady_mix(m, s, COST, share)
            r.update(kind="dca", idle_cash_average_gap=(plans.dca(idle, s, COST, every) - lump).mean() * STAKE,
                     idle_cash_beats_lump_share=ahead(plans.dca(idle, s, COST, every), lump).mean(),
                     steady_mix=dict(share=share, average_end=mix.mean() * STAKE, spread_sd=mix.std(ddof=1) * STAKE,
                                     p5=np.percentile(mix, 5) * STAKE, worst_end=mix.min() * STAKE,
                                     dca_beats_mix_share=(v > mix).mean(), average_gap=(v - mix).mean() * STAKE,
                                     average_gap_range=plans.bootstrap_ranges((v - mix) * STAKE, N_BOOT, SEED),
                                     spread_ratio=v.std(ddof=1) / mix.std(ddof=1)),
                     stamps=dict(beats_chance=NO_PREDICTION, beats_real_world_odds=NO_PREDICTION,
                                 beats_lump_sum=dict(passed=all(c.passed for c in ck), checks=[c.to_dict() for c in ck])))
            block["plans"][f"DCA {months} months, {label}"] = r
        null = plans.scrambled_skill(m, s, DIPS, COST, n_twins, SEED) if months == MONTHS else None
        for j, drop in enumerate(DIPS if months == MONTHS else ()):
            wait = plans.dip_waits(m, s, drop)
            v = plans.buy_after(m, s, wait, COST)
            ck = lump_checks(v, plans.buy_after(m, s, wait, 2 * COST), plans.buy_after(m, s, wait, COST, late=1), lump, lump2)
            tw = plans.dip_twins(m, s, wait, COST, n_twins, SEED)
            skill = plans.timing_skill(m, s, wait, COST)
            st = verdict.stamps(skill, null[:, j], ck)
            st["beats_lump_sum"] = st.pop("beats_voo")
            buys = [np.array([e if w < 0 else i + w]) for i, e, w in zip(s.i, s.e, wait)]
            r = describe(v, lump, cash, plans.worst_drops(m, s, buys, COST), at)
            idle_v = plans.buy_after(idle, s, wait, COST)
            r.update(kind="dip", hit_deadline_share=(wait < 0).mean(), bought_day_one_share=(wait == 0).mean(),
                     idle_cash_average_gap=(idle_v - lump).mean() * STAKE,
                     idle_cash_beats_lump_share=ahead(idle_v, lump).mean(),
                     timing_skill=skill * STAKE,
                     twins=dict(n=n_twins, seed=SEED, kind="scrambled markets",
                                timing_skill={f"p{p}": np.percentile(null[:, j], p) * STAKE for p in (5, 50, 95, 97)}),
                     first_design_percentile=verdict.percentile_among(float(v.mean()), tw),
                     stamps=st)
            block["plans"][f"Dip {drop:.0%}"] = r
        out[f"{months} months"] = block
    return out


def every_day_check(m: plans.Market, first: str) -> dict:
    """12 parts 21 trading days apart, starting on every trading day: does using month starts only matter?"""
    i = np.arange(int(np.searchsorted(m.index, pd.Timestamp(first))), len(m.index) - 252)
    s = plans.Starts(i, i[:, None] + 21 * np.arange(12), i + 252)
    v, lump = plans.dca(m, s, COST), plans.lump(m, s, COST)
    return dict(starts=len(i), beats_lump_share=(v > lump).mean(), average_gap=(v - lump).mean() * STAKE)


def by_start(m: plans.Market, first: str) -> dict:
    """Ending values for every start month, for the charts: the default plans, results only (no prices)."""
    s = plans.month_starts(m.index, MONTHS, first)
    r = lambda x: np.round(np.asarray(x) * STAKE, 2).tolist()
    return dict(start=[str(d.date()) for d in m.index[s.i]], lump=r(plans.lump(m, s, COST)), dca=r(plans.dca(m, s, COST)),
                steady_mix=r(plans.steady_mix(m, s, COST, plans.average_share(MONTHS))), cash=r(plans.stay_in_cash(m, s)),
                dip10=r(plans.buy_after(m, s, plans.dip_waits(m, s, .10), COST)))


# ---- after the run: ties, and how odd the number of passes is ---------------------------------------------------------

def win_tie_lose(ticker: str) -> dict:
    """A dip rule that is already in a dip buys on day one, exactly like the lump sum: a tie, not a loss."""
    m = fund(ticker)
    s = plans.month_starts(m.index, MONTHS, FIRST[ticker])
    lump, out = plans.lump(m, s, COST), {}
    for d in DIPS:
        v = plans.buy_after(m, s, plans.dip_waits(m, s, d), COST)
        g, win, lose = (v - lump) * STAKE, ahead(v, lump), ahead(lump, v)
        out[f"Dip {d:.0%}"] = dict(ahead=win.mean(), tied=(~win & ~lose).mean(), behind=lose.mean(),
                                   average_when_ahead=g[win].mean(), average_when_behind=g[lose].mean())
    return out


def _joint(job) -> np.ndarray:
    """Every market scrambled with the same shuffle of dates, so markets that move together still do."""
    seed, n = job
    ms = {k: fund(k) for k in FIRST}
    ss = {k: plans.month_starts(m.index, MONTHS, FIRST[k]) for k, m in ms.items()}
    days = ms["SPY"].index
    rng, out = np.random.default_rng([SEED, seed]), np.empty((n, len(ms), len(DIPS)))
    for q in range(n):
        order = days[plans.shuffle_blocks(len(days), 21, rng)]
        for a, (k, m) in enumerate(ms.items()):
            j = m.index.get_indexer(order)
            x = plans.reorder(m, j[j >= 0])
            out[q, a] = [plans.timing_skill(x, ss[k], plans.dip_waits(x, ss[k], d), COST) for d in DIPS]
    return out


def passes_by_luck(n: int, workers: int) -> dict:
    """How many of the 21 dip settings would pass "beats chance" if none had any timing skill?"""
    with ProcessPoolExecutor(workers) as ex:
        null = np.concatenate(list(ex.map(_joint, [(k, n // workers) for k in range(workers)])))
    rank = null.argsort(axis=0).argsort(axis=0) / len(null)                 # share of scrambles below each one
    count = (rank >= .95).sum(axis=(1, 2))
    return dict(scrambles=len(null), average_passes=count.mean(), share_with_4_or_more=(count >= 4).mean(),
                share_with_none=(count == 0).mean(), note="run after seeing the results, not in the frozen plan")


# ---- the method check, on made-up prices -----------------------------------------------------------------------------

def _fake(job) -> list[float]:
    """Percentile of each dip rule on one made-up market with no signal in it."""
    k, clustered, n_twins = job
    rng = np.random.default_rng([SEED, k, int(clustered)])
    T, sd, mu, cash = 407 * 21, 0.18 / 252 ** .5, 0.10 / 252, 0.025 / 252
    z = rng.standard_normal(T)
    if clustered:                                              # GARCH(1,1): calm and stormy spells, same average size
        a, b, r, var = 0.09, 0.90, np.empty(T), sd ** 2
        for t in range(T):
            r[t] = var ** .5 * z[t]
            var = (1 - a - b) * sd ** 2 + a * r[t] ** 2 + b * var
    else:
        r = sd * z
    p = 100 * np.cumprod(1 + np.maximum(mu + r, -0.5))
    m = plans.Market(pd.RangeIndex(T), np.r_[100.0, p[:-1]], p, np.full(T, cash))
    b = np.arange(0, T, 21)
    grid = b[np.arange(len(b) - 12)[:, None] + np.arange(13)]
    s = plans.Starts(grid[:, 0], grid[:, :-1], grid[:, -1])
    out = []
    null = plans.scrambled_skill(m, s, DIPS, COST, n_twins, k)
    for j, drop in enumerate(DIPS):
        w = plans.dip_waits(m, s, drop)
        out.append(verdict.percentile_among(plans.timing_skill(m, s, w, COST), null[:, j]))
    return out


def calibrate(sims: int, n_twins: int, workers: int) -> dict:
    out = dict(simulated_markets=sims, twins_each=n_twins, target=0.05,
               exact_rate_with_this_many_twins=(int(n_twins * .05) + 1) / (n_twins + 1), note="no-signal prices, 395 start months each")
    with ProcessPoolExecutor(workers) as ex:
        for name, cl in (("constant volatility", False), ("clustered volatility", True)):
            p = np.array(list(ex.map(_fake, [(k, cl, n_twins) for k in range(sims)], chunksize=10)))
            out[name] = {f"Dip {d:.0%}": dict(pass_rate=(p[:, j] >= verdict.CHANCE_PCT).mean(),
                                              standard_error=float((.05 * .95 / sims) ** .5),
                                              pass_rate_97=(p[:, j] >= verdict.REAL_WORLD_PCT).mean(),
                                              median_percentile=np.median(p[:, j])) for j, d in enumerate(DIPS)}
            for d, x in out[name].items():
                print(f"  {name}, {d}: passes chance {x['pass_rate']:.1%} (target 5%, ±{x['standard_error']:.1%}), "
                      f"median percentile {x['median_percentile']:.0f}", flush=True)
    return out


# ---- command line ----------------------------------------------------------------------------------------------------

def _say(market: str, res: dict):
    for h, b in res.items():
        for name, r in b["plans"].items():
            ls, extra = r["stamps"]["beats_lump_sum"]["passed"], ""
            if r["kind"] == "dip":
                extra = f" | chance {r['stamps']['beats_chance']['percentile']:.1f}"
            print(f"  {market} {name}: beats lump in {r['beats_lump_share']:.0%} of {b['starts']}, average gap "
                  f"${r['average_gap']:+,.0f} | beats lump sum: {'PASS' if ls else 'FAIL'}{extra}", flush=True)


def _one(job):
    name, n = job
    if name == "SPY":
        m = fund(name)
        return name, dict(res=run_market(m, FIRST[name], n), every_day=every_day_check(m, FIRST[name]), series=by_start(m, FIRST[name]))
    if name in FIRST:
        return name, dict(res=run_market(fund(name), FIRST[name], n))
    m = index_since_1928()
    return name, dict(res=run_market(m if "T-bills" in name else m.without_interest(), "1928-01", n))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ep02", description="Dollar-cost averaging vs lump sum")
    ap.add_argument("what", choices=["calibrate", "run", "extras"])
    ap.add_argument("--twins", type=int, default=None)
    ap.add_argument("--sims", type=int, default=400)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[2] / "out" / "ep02")
    a = ap.parse_args(argv)
    t0 = time.time()
    if a.what == "calibrate":
        res = calibrate(a.sims, a.twins or 199, a.workers)
        results.write_json(res, a.out / "ep02_calibration.json")
    elif a.what == "extras":
        res = dict(win_tie_lose={k: win_tie_lose(k) for k in FIRST}, passes_by_luck=passes_by_luck(a.twins or 2000, a.workers))
        results.write_json(res, a.out / "ep02_extras.json")
        print(res["passes_by_luck"])
    else:
        n = a.twins or N_TWINS
        names = list(FIRST) + ["S&P 500 since 1928, T-bills", "S&P 500 since 1928, no income"]
        with ProcessPoolExecutor(a.workers) as ex:
            got = dict(ex.map(_one, [(k, n) for k in names]))
        for k in names:
            _say(k, got[k]["res"])
        dips = [r["stamps"]["beats_chance"]["passed"] for k in FIRST for r in got[k]["res"]["12 months"]["plans"].values()
                if r["kind"] == "dip"]
        lumps = [r["stamps"]["beats_lump_sum"]["passed"] for k in FIRST for b in got[k]["res"].values() for r in b["plans"].values()]
        res = dict(meta=dict(end=END, seed=SEED, twins=n, bootstrap=N_BOOT, cost_per_side=COST, stake=STAKE,
                             data="Yahoo (auto-adjusted), FRED DGS3MO, TB3MS, M1329AUSM193NNBR", versions=results._versions()),
                   markets={k: got[k]["res"] for k in FIRST}, long_check={k: got[k]["res"] for k in names if k not in FIRST},
                   every_day_check=got["SPY"]["every_day"],
                   count=dict(settings=len(lumps), beat_lump_sum=sum(lumps), dip_settings=len(dips),
                              dips_beating_chance=sum(dips), expected_by_luck=.05 * len(dips)))
        results.write_json(res, a.out / "ep02_run.json")
        results.write_json(got["SPY"]["series"], a.out / "ep02_spy_by_start.json")
        print(res["count"])
    print(f"done in {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
