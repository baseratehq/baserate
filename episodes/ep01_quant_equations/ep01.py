#!/usr/bin/env python3
"""Episode 1: "the seven quant equations", tested against chance, doing nothing, and the real-world odds.

A viral post says seven public equations (Kelly, Kalman, Hawkes, Hurst, Ornstein-Uhlenbeck, Shannon entropy and
Benford) are the whole quant stack, and that you should backtest them on free data. None of them is a trading rule,
so each one testable on daily data gets the most common textbook rule built around it (``ep01_rules.py``, fixed
before any run), and every rule and setting goes through the house's three tests:

1. **Beats chance:** after-cost total return at or above the 95th percentile of 10,000 twins. A twin keeps the
   rule's own stretches in and out of the market, each with its length and side, and deals them out in a random
   order (``baserate/framework/hold.py``): same trades, same time in the market, random timing.
2. **Beats VOO:** over the full window, in both halves, with costs doubled, and with every fill one day late.
3. **Beats the real-world odds:** at or above the 97th percentile of the same twins.

Data: Yahoo daily bars (split- and dividend-adjusted) and FRED's 3-month T-bill, free and keyless. Costs 2 bps a side.

    python -m baserate.framework run ep01 run                 # every rule, setting and instrument (~10-20 min)
    python -m baserate.framework run ep01 run --twins 2000    # faster, rougher
    python -m baserate.framework run ep01 kelly               # the Kelly segment
    python -m baserate.framework run ep01 benford             # the Benford demo
    python -m baserate.framework run ep01 charts              # the seven figures, from the three JSON files
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # repo root, so this runs as a plain script
sys.path.insert(0, str(Path(__file__).resolve().parent))

from baserate.framework import benchmark, hold, results, verdict  # noqa: E402
from baserate.framework import data as fdata  # noqa: E402
from baserate.framework.robustness import Check  # noqa: E402
from baserate.framework.sources import yahoo  # noqa: E402
from baserate.quant import benford, kelly  # noqa: E402

import ep01_rules as rules  # noqa: E402

SEED = 20261213
N_TWINS = 10_000
COST = 0.0002                       # 2 bps a side
END = "2026-12-11"                  # pinned: later bars can't move the episode's numbers
START = {"SPY": "1995-01-03", "QQQ": "2001-01-02", "IWM": "2002-01-02", "TLT": "2004-01-02", "GLD": "2006-01-03"}
PAIRS = {"KO/PEP": ("KO", "PEP", "1995-01-03"), "GDX/GLD": ("GDX", "GLD", "2008-01-02")}

KALMAN_Q = (0.001, 0.003, 0.01, 0.03, 0.1)
HURST_WINDOW, HURST_BAND = (64, 128, 256), (0.03, 0.05, 0.10)
OU_ENTRY, OU_LOOKBACK = (1.5, 2.0, 2.5), (126, 252)
ENT_WINDOW, ENT_PCT = (30, 60, 120), (40, 50, 60)
HAWKES_K = (1.5, 2.0, 3.0)
DEFAULTS = {"kalman": 0.01, "hurst": (128, 0.05), "ou": (2.0, 252), "entropy": (60, 50), "hawkes": 2.0}


# ---- data ----------------------------------------------------------------------------------------------------------

class Instrument:
    """One ticker's full history (for the indicators) and its scored window (for the returns)."""

    def __init__(self, ticker: str, start: str, end: str = END):
        self.ticker = ticker
        self.full = yahoo.daily(ticker)
        self.md = fdata.load(ticker, start, end)
        self.off = int(self.full.index.get_loc(self.md.index[0]))
        if not self.full.index[self.off: self.off + len(self.md)].equals(self.md.index):
            raise ValueError(f"{ticker}: window and history don't line up")

    def window(self, sig: rules.Signal) -> tuple[np.ndarray, int]:
        tgt = np.asarray(sig.target)[self.off: self.off + len(self.md)]
        return tgt, max(0, sig.first_valid - self.off)


def _bench(index: pd.DatetimeIndex):
    first = str(index[0].date())
    bmd = fdata.load(benchmark.choose_ticker(first), first, str(index[-1].date()), cash="none")
    return benchmark.aligned(bmd, index)


# ---- one rule through the three tests ------------------------------------------------------------------------------

def evaluate(name: str, legs: hold.Legs, index: pd.DatetimeIndex, target, start: int, bench, n_twins: int,
             seed: int, random_side: bool = False, base_total: float | None = None) -> dict:
    res = hold.run(legs, target, COST)
    T = len(index)
    out = dict(variant=name, window=[str(index[0].date()), str(index[-1].date())], bars=T,
               trades=res.trades, exposure=res.exposure, total_return=res.total_return)
    if res.trades < 10:
        out["note"] = "fewer than 10 trades: too few to test"
        return out
    years = (index[-1] - index[0]).days / 365.25
    eq = res.equity
    a = T // 2
    dbl = hold.run(legs, target, 2 * COST).total_return
    late = hold.run(legs, target, COST, late=True).total_return
    checks = [Check("full window", res.total_return, bench.total_return),
              Check("first half", float(eq[a - 1] - 1), bench.segment(0, a - 1)),
              Check("second half", float(eq[-1] / eq[a - 1] - 1), bench.segment(a, T - 1)),
              Check("costs doubled", dbl, bench.total_return),
              Check("one bar late", late, bench.total_return)]
    tw = hold.twins(legs, target, COST, n=n_twins, seed=seed, start=start, random_side=random_side)
    stamps = verdict.stamps(res.total_return, tw, checks)
    q = lambda p: float(np.percentile(tw, p))
    out.update(cagr=float((1 + res.total_return) ** (1 / years) - 1),
               max_drawdown=hold.max_drawdown(eq),
               costs_doubled=dbl, one_bar_late=late, benchmark=bench.ticker, benchmark_return=bench.total_return,
               split_date=str(index[a - 1].date()),
               twins=dict(n=n_twins, seed=seed, random_side=random_side,
                          total_return={f"p{p}": q(p) for p in (5, 50, 95, 97)},
                          strategy_percentile=stamps["beats_chance"]["percentile"],
                          histogram=_hist(tw, res.total_return)),
               stamps=stamps)
    if base_total is not None:
        out["unfiltered_base_return"] = base_total
    return out


def _hist(x: np.ndarray, s: float, bins: int = 40) -> dict:
    lo, hi = float(min(np.min(x), s)), float(max(np.max(x), s))
    counts, edges = np.histogram(x, bins=bins, range=(lo, hi))
    return dict(edges=edges.tolist(), counts=counts.tolist(), strategy=float(s))


def _say(v: dict, t0: float):
    if "stamps" in v:
        s = v["stamps"]
        print(f"  {v['variant']}: {v['trades']} trades, in market {v['exposure']:.0%}, total {v['total_return']:+.1%} "
              f"(twins median {v['twins']['total_return']['p50']:+.1%}, {v['benchmark']} {v['benchmark_return']:+.1%}) | "
              f"chance {'PASS' if s['beats_chance']['passed'] else 'FAIL'} ({v['twins']['strategy_percentile']:.1f}) "
              f"| VOO {'PASS' if s['beats_voo']['passed'] else 'FAIL'} | odds "
              f"{'PASS' if s['beats_real_world_odds']['passed'] else 'FAIL'}  [{time.time() - t0:.0f}s]", flush=True)
    else:
        print(f"  {v['variant']}: {v['trades']} trades: {v.get('note')}", flush=True)


# ---- the run -------------------------------------------------------------------------------------------------------

def single_asset(inst: Instrument, n_twins: int, seed: int, hawkes_too: bool) -> dict:
    md, c = inst.md, inst.full["close"].to_numpy(float)
    legs = hold.Legs(o=md.o, c=md.c, cash=md.cash)
    bench = _bench(md.index)
    out = {}

    def go(name, sig, random_side=False, base_total=None, planned=True):
        t0 = time.time()
        tgt, start = inst.window(sig)
        v = evaluate(name, legs, md.index, tgt, start, bench, n_twins, seed, random_side, base_total)
        v["default"] = name in DEFAULT_NAMES
        v["planned"] = planned
        out[name] = v
        _say(v, t0)

    for q in KALMAN_Q:
        go(f"Kalman, q/r {q:g}", rules.kalman_trend(c, q))
        go(f"EMA control for Kalman q/r {q:g} (span {rules.kalman.ema_span(q):.1f})", rules.ema_trend(c, q))
    for w in HURST_WINDOW:
        for b in HURST_BAND:
            go(f"Hurst, window {w}, band {b:g}", rules.hurst_regime(c, w, b))
    buy_hold = hold.run(legs, np.ones(len(md)), COST).total_return
    kal = rules.kalman_trend(c, DEFAULTS["kalman"])
    kal_total = hold.run(legs, inst.window(kal)[0], COST).total_return
    for w in ENT_WINDOW:
        for p in ENT_PCT:
            f = rules.low_entropy(c, w, p)
            go(f"Entropy filter on buy-and-hold, window {w}, {p}th pct", f, base_total=buy_hold)
            # The frozen plan put entropy-on-Kalman on SPY only; the other markets ran it too, reported separately.
            go(f"Entropy filter on Kalman, window {w}, {p}th pct", rules.filtered(kal, f), base_total=kal_total,
               planned=hawkes_too)
    if hawkes_too:
        for k in HAWKES_K:
            go(f"Hawkes calm filter, k {k:g}", rules.hawkes_calm(c, inst.full.index, k), base_total=buy_hold)
    return out


DEFAULT_NAMES = {"Kalman, q/r 0.01", "Hurst, window 128, band 0.05", "Entropy filter on buy-and-hold, window 60, 50th pct",
                 "Entropy filter on Kalman, window 60, 50th pct", "Hawkes calm filter, k 2",
                 "Pairs KO/PEP, entry 2, lookback 252", "Pairs GDX/GLD, entry 2, lookback 252"}


class Pair:
    """Both legs of a pair: full closes for the signal, the scored window's bars for the returns."""

    def __init__(self, label: str):
        ta, tb, start = PAIRS[label]
        A, B = Instrument(ta, start), Instrument(tb, start)
        if not A.md.index.equals(B.md.index):
            raise ValueError(f"{label}: the two legs' trading days differ")
        full = A.full.index.intersection(B.full.index)
        self.label, self.index = label, A.md.index
        self.ca, self.cb = A.full["close"].reindex(full).to_numpy(float), B.full["close"].reindex(full).to_numpy(float)
        self.off = int(full.get_loc(A.md.index[0]))
        self.legs = hold.Legs(o=np.c_[A.md.o, B.md.o], c=np.c_[A.md.c, B.md.c], cash=A.md.cash)
        self.bench = _bench(A.md.index)

    def signal(self, entry: float, lookback: int) -> tuple[np.ndarray, int]:
        sig = rules.ou_pair(self.ca, self.cb, lookback=lookback, entry=entry)
        return sig.target[self.off: self.off + len(self.index)], max(0, sig.first_valid - self.off)


def pairs(n_twins: int, seed: int) -> dict:
    out = {}
    for label in PAIRS:
        P = Pair(label)
        for e in OU_ENTRY:
            for lb in OU_LOOKBACK:
                t0 = time.time()
                tgt, start = P.signal(e, lb)
                name = f"Pairs {label}, entry {e:g}, lookback {lb}"
                v = evaluate(name, P.legs, P.index, tgt, start, P.bench, n_twins, seed, random_side=True)
                v["default"] = name in DEFAULT_NAMES
                v["planned"] = True
                out[name] = v
                _say(v, t0)
    return out


def forking_paths(res: dict) -> dict:
    """How many variants pass "beats chance", against the ~5% luck alone lets through.

    ``frozen`` counts the variants the plan fixed before the run; ``all_run`` adds the ones that ran beyond it. The EMA
    controls are not counted: they are the Kalman rule's control, not separate tries.
    """
    def count(keep):
        tested = [(k, n) for k, block in res.items() for n, v in block.items()
                  if "stamps" in v and not n.startswith("EMA control") and keep(v)]
        passed = [(k, n) for k, n in tested if res[k][n]["stamps"]["beats_chance"]["passed"]]
        m, k = len(tested), len(passed)
        return dict(tested=m, passed=k, expected_by_luck=0.05 * m,
                    chance_of_at_least_this_many_if_independent=float(1 - binom_cdf(k - 1, m, 0.05)) if k else 1.0,
                    beats_voo=sum(res[a][b]["stamps"]["beats_voo"]["passed"] for a, b in tested),
                    passes=[f"{a}: {b}" for a, b in passed])
    return dict(frozen=count(lambda v: v.get("planned", True)), all_run=count(lambda v: True))


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k), X ~ Binomial(n, p), exact."""
    from math import comb
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def diagnostics(n_twins: int, seed: int) -> dict:
    """Two checks found after the frozen run, reported as diagnostics: no stamps, not counted as tries."""
    inst = Instrument("SPY", START["SPY"])
    md, c = inst.md, inst.full["close"].to_numpy(float)
    legs = hold.Legs(o=md.o, c=md.c, cash=md.cash)
    out = {}
    # Kalman against its EMA control: how many bars hold a different position, on every setting.
    out["kalman_vs_ema_bars_that_differ"] = {
        f"{q:g}": int(np.sum(inst.window(rules.kalman_trend(c, q))[0] != inst.window(rules.ema_trend(c, q))[0]))
        for q in KALMAN_Q}
    # The default Kalman rule turned upside down: in when the close is below the filter.
    tgt, start = inst.window(rules.kalman_trend(c, DEFAULTS["kalman"]))
    inv = np.where(np.arange(len(tgt)) >= start, 1 - tgt, 0.0)
    r = hold.run(legs, inv, COST)
    tw = hold.twins(legs, inv, COST, n=n_twins, seed=seed, start=start)
    out["inverted_kalman"] = dict(rule="long while the close is below the Kalman level (q/r 0.01), flat above",
                                  trades=r.trades, exposure=r.exposure, total_return=r.total_return,
                                  twins_median=float(np.median(tw)), percentile=verdict.percentile_among(r.total_return, tw))
    # The Hawkes filter's worst drawdown against its twins' (same spells, random order) and buy-and-hold's.
    bh = hold.run(legs, np.ones(len(md)), COST)
    out["hawkes_drawdown"] = {"buy_and_hold": dict(max_drawdown=hold.max_drawdown(bh.equity), total_return=bh.total_return)}
    for k in HAWKES_K:
        tgt, start = inst.window(rules.hawkes_calm(c, inst.full.index, k))
        r = hold.run(legs, tgt, COST)
        dd = hold.twins(legs, tgt, COST, n=n_twins, seed=seed, start=start, stat="max_drawdown")
        mdd = hold.max_drawdown(r.equity)
        out["hawkes_drawdown"][f"k {k:g}"] = dict(
            max_drawdown=mdd, total_return=r.total_return, exposure=r.exposure,
            twins_max_drawdown={f"p{p}": float(np.percentile(dd, p)) for p in (5, 50, 95)},
            share_of_twins_at_least_as_shallow=float(np.mean(dd >= mdd)))
    return out


def run(n_twins: int, seed: int) -> dict:
    res = {}
    for t, start in START.items():
        print(f"{t}: {start} to {END}", flush=True)
        res[t] = single_asset(Instrument(t, start), n_twins, seed, hawkes_too=(t == "SPY"))
    print("pairs", flush=True)
    res["pairs"] = pairs(n_twins, seed)
    print("diagnostics", flush=True)
    diag = diagnostics(n_twins, seed)
    return dict(meta=dict(episode="ep01", title="the seven quant equations", end=END, starts=START,
                          pairs={k: v for k, v in PAIRS.items()}, cost_per_side=COST, n_twins=n_twins, seed=seed,
                          data="Yahoo daily (adjusted), FRED DGS3MO; free and keyless",
                          twin_rule="the rule's own in/out spells, dealt in a random order (pairs: random side too)"),
                results=res, forking_paths=forking_paths(res), diagnostics=diag, versions=results._versions())


# ---- Kelly and Benford ---------------------------------------------------------------------------------------------

def kelly_segment(seed: int) -> dict:
    out = {"cold_open": {}}
    coin = 0.482           # Episode 0: 10,000 random traders at 1:1 on SPY won 48.2% of their trades
    for claim in (0.94, 0.70):
        f = kelly.fraction(claim)
        out["cold_open"][f"{claim:.0%}"] = dict(kelly_bet=f, at_win_rate=coin, growth_per_bet=kelly.growth(f, coin),
                                               bets_to_lose_half=kelly.bets_to_lose(0.5, f, coin),
                                               bets_to_lose_99pct=kelly.bets_to_lose(0.99, f, coin))
    rng = np.random.default_rng(seed)
    p, n_bets, paths = 0.55, 1_000, 10_000
    wins = rng.random((paths, n_bets)) < p
    sim = {}
    for lam in (1.0, 0.5, 0.25):
        f = lam * kelly.fraction(p)
        logeq = np.cumsum(np.where(wins, np.log1p(f), np.log1p(-f)), axis=1)
        sim[f"{lam:g} Kelly"] = dict(fraction=f, share_ever_halved=float(np.mean(logeq.min(1) <= np.log(0.5))),
                                     theory=0.5 ** (2 / lam - 1), median_final=float(np.exp(np.median(logeq[:, -1]))))
    out["known_edge_simulation"] = dict(p=p, payoff=1.0, bets=n_bets, paths=paths, results=sim)
    out["sizing_the_rules_on_SPY"] = kelly_rules()
    return out


def kelly_sizing(target: np.ndarray, legs: hold.Legs, min_spells: int = 20, cap: float = 2.0) -> dict:
    """Size each spell of a rule by Kelly, estimated only from the spells finished before it starts.

    f = mean / variance of the per-spell returns so far, clipped to [0, cap]. Until ``min_spells`` spells have
    finished, the rule runs at 1x (as unsized), so the comparison isolates what Kelly sizing adds.
    """
    tgt = np.asarray(target, float).reshape(len(target), -1)
    g = hold.log_growth(legs, tgt, COST)
    st = hold.state(tgt)
    starts, lengths, vals = hold._spells(st)
    spells = [(s0, s0 + ln - 1) for s0, ln, v in zip(starts, lengths, vals) if v != 0]
    rets = [float(np.expm1(g[a: min(b + 2, len(g))].sum())) for a, b in spells]    # through the exit at the next open
    out = {"unsized": dict(total_return=float(np.exp(g.sum()) - 1), max_drawdown=hold.max_drawdown(np.exp(np.cumsum(g))))}
    for lam in (1.0, 0.5, 0.25):
        scale = np.ones(len(tgt))
        for i, (a, b) in enumerate(spells):
            done = [r for (a2, b2), r in zip(spells[:i], rets[:i]) if b2 + 1 < a]
            if len(done) >= min_spells:
                m, v = np.mean(done), np.var(done, ddof=1)
                scale[a: b + 1] = lam * float(np.clip(m / v if v > 0 else 0.0, 0.0, cap))
        r = hold.run(legs, tgt * scale[:, None], COST)
        out[f"{lam:g} Kelly"] = dict(total_return=r.total_return, max_drawdown=hold.max_drawdown(r.equity),
                                     mean_size=float(scale[st != 0].mean()) if np.any(st != 0) else 0.0)
    return out


def kelly_rules() -> dict:
    inst = Instrument("SPY", START["SPY"])
    md, c = inst.md, inst.full["close"].to_numpy(float)
    legs = hold.Legs(o=md.o, c=md.c, cash=md.cash)
    sigs = {"Kalman, q/r 0.01": rules.kalman_trend(c, 0.01),
            "Hurst, window 128, band 0.05": rules.hurst_regime(c, 128, 0.05),
            "Entropy filter on buy-and-hold, window 60, 50th pct": rules.low_entropy(c, 60, 50),
            "Hawkes calm filter, k 2": rules.hawkes_calm(c, inst.full.index, 2.0)}
    return {k: kelly_sizing(inst.window(v)[0], legs) for k, v in sigs.items()}


def benford_demo() -> dict:
    inst = Instrument("SPY", START["SPY"])
    vol = inst.full["volume"].iloc[inst.off: inst.off + len(inst.md)]
    return dict(ticker="SPY", window=[str(inst.md.index[0].date()), END], **benford.test(vol.to_numpy(float)))


def chart_data(seed: int) -> dict:
    """The curves the figures need that the JSON files don't hold."""
    inst = Instrument("SPY", START["SPY"])
    md, c = inst.md, inst.full["close"].to_numpy(float)
    legs = hold.Legs(o=md.o, c=md.c, cash=md.cash)

    def eq(sig):
        return hold.run(legs, inst.window(sig)[0] if sig is not None else np.ones(len(md)), COST).equity

    def dd(e):
        return (e / np.maximum.accumulate(np.r_[1.0, e])[1:] - 1).tolist()

    bh, haw = eq(None), eq(rules.hawkes_calm(c, inst.full.index, DEFAULTS["hawkes"]))
    rng = np.random.default_rng(seed)               # the same draws as kelly_segment's first 60 paths
    p = 0.55
    wins = rng.random((60, 1_000)) < p
    paths = {f"{lam:g}": np.cumsum(np.where(wins, np.log1p(lam * kelly.fraction(p)), np.log1p(-lam * kelly.fraction(p))),
                                   axis=1).tolist() for lam in (1.0, 0.25)}
    return dict(dates=[str(x.date()) for x in md.index], buy_hold=bh.tolist(),
                kalman=eq(rules.kalman_trend(c, DEFAULTS["kalman"])).tolist(),
                ema=eq(rules.ema_trend(c, DEFAULTS["kalman"])).tolist(),
                dd_buy_hold=dd(bh), dd_hawkes=dd(haw), kelly_paths=paths)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ep01", description=__doc__.splitlines()[0])
    ap.add_argument("job", choices=["run", "kelly", "benford", "charts"])
    ap.add_argument("--twins", type=int, default=N_TWINS)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", default="out/ep01")
    a = ap.parse_args(argv)
    if a.job == "run":
        res = run(a.twins, a.seed)
        for k, fp in res["forking_paths"].items():
            print(f"forking paths ({k}): {fp['passed']} of {fp['tested']} pass 'beats chance'; "
                  f"luck alone ~{fp['expected_by_luck']:.1f}; {fp['beats_voo']} beat VOO")
    elif a.job == "charts":
        import json
        import ep01_charts
        load = lambda j: json.loads((Path(a.out) / f"ep01_{j}.json").read_text())
        paths = ep01_charts.all_figures(load("run"), load("kelly"), load("benford"), chart_data(a.seed), a.out)
        for p in paths:
            print("wrote", p)
        return 0
    elif a.job == "kelly":
        res = kelly_segment(a.seed)
    else:
        res = benford_demo()
    p = results.write_json(res, Path(a.out) / f"ep01_{a.job}.json")
    print("wrote", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
