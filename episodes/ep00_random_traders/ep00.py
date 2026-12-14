#!/usr/bin/env python3
"""Episode 0 on the framework: win rate by accident + 10,000 random traders.

Two jobs:

1. ``reproduce`` rebuilds Episode 0's original results.json through the framework's engine. It must match the
   original script bit for bit on the same data (tests/test_framework_regression_ep00.py checks the core).
2. ``verdict`` is new: it runs the framework's three tests on Episode 0's headline rules. The "strategy" is
   itself a dice-roll trader (Episode 0's point is that the rules, not the entries, make the win rate), so it
   should land among its twins and fail "beats chance" — a check that the stamps behave, not a new claim.

Data: SPY (Yahoo, adjusted) from the shared cache; ATR seeded from 2005-10-01 exactly as the original script
did; flat days earn Yahoo's ^IRX, as the original did. Everything else uses the framework defaults.

    python -m baserate.framework run ep00 reproduce --charts        # the episode's numbers and six figures
    python -m baserate.framework run ep00 verdict --charts          # the three stamps and four verdict charts
    python -m baserate.framework run ep00 reproduce --seed 7 --ratio 3   # change the dice, or the stop
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # repo root, so this runs as a plain script

from baserate.framework import benchmark, data, engine, results  # noqa: E402
from baserate.framework.sources import yahoo  # noqa: E402
from baserate.framework.strategy import CostSpec, ExitSpec, Level, RandomEntries, RunConfig  # noqa: E402
from baserate.framework.twins import TwinEntries  # noqa: E402

SEED = 20261213
START = "2006-01-03"
END = "2026-12-11"             # the episode's last trading day, pinned so later Yahoo bars can't move its numbers
WARMUP = "2005-10-01"          # the original script downloaded from here, so its ATR was seeded here
N_TRADERS = 10_000
P_ENTRY = 0.20
ATR_LEN = 14
MAX_HOLD = 20
COST_SIDE = 0.0002
HEADLINE = dict(k_target=0.5, ratio=5.0)
SWEEP_RATIOS = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0]
K_TARGET = 0.5


def market(refresh: bool = False):
    return data.build(yahoo.daily("SPY", refresh), "SPY", START, END, atr_len=ATR_LEN, cash=yahoo.irx_daily(refresh),
                      warmup_start=WARMUP, meta=dict(source="Yahoo (yfinance, auto_adjust=True)", cash="Yahoo ^IRX"))


def exits(ratio: float, k_target: float = K_TARGET) -> ExitSpec:
    return ExitSpec(stop=Level("atr", k_target * ratio), target=Level("atr", k_target), max_hold=MAX_HOLD)


def simulate(md, n, ratio, seed=SEED, cost=COST_SIDE, p=P_ENTRY, keep_curves=False):
    return engine.run(md, n, TwinEntries(n, p, rng=np.random.default_rng(seed)), exits(ratio), cost,
                      record_daily=(), curve_step=5 if keep_curves else None)


# ---- Episode 0's own statistics, unchanged so its results.json reproduces key for key --------------------------

def longest_streak(mon):
    m = np.diff(np.concatenate([np.ones((mon.shape[0], 1), np.float32), mon], axis=1), axis=1) > 0
    best = np.zeros(m.shape[0], int); cur = np.zeros(m.shape[0], int)
    for j in range(m.shape[1]):
        cur = np.where(m[:, j], cur + 1, 0); best = np.maximum(best, cur)
    return best


def trade_stats(tr):
    w = tr[tr > 0]; lo = tr[tr <= 0]
    wr = len(w) / len(tr); aw = w.mean(); al = lo.mean()
    return dict(n_trades=int(len(tr)), win_rate=wr, avg_win=float(aw), avg_loss=float(al),
                payoff=float(aw / -al), breakeven_win_rate=float(-al / (aw - al)), expectancy=float(tr.mean()))


def reproduce(md, seed: int = SEED, ratio: float = HEADLINE["ratio"]) -> tuple[dict, dict]:
    """Episode 0's results.json, computed through the framework engine, plus the arrays its charts need.

    With the defaults it reproduces the original exactly. ``seed`` changes every random draw; ``ratio`` changes the
    headline stop:target ratio of the demos (the sweep always covers SWEEP_RATIOS)."""
    T = len(md); idx = md.index
    years = (idx[-1] - idx[0]).days / 365.25
    bh = md.c / md.o[0]
    bh_total = float(bh[-1] - 1); bh_cagr = float(bh[-1] ** (1 / years) - 1)
    bh_mdd = float((bh / np.maximum.accumulate(np.maximum(bh, 1.0)) - 1).min())
    bh_me = bh[np.r_[np.where(idx.month[1:] != idx.month[:-1])[0], T - 1]]
    bh_mret = np.diff(np.r_[1.0, bh_me]) / np.r_[1.0, bh_me[:-1]]
    res = dict(meta=dict(run=dt.datetime.now().isoformat(timespec="seconds"), seed=seed, first_day=str(idx[0].date()),
        last_day=str(idx[-1].date()), trading_days=T, years=round(years, 2), n_traders=N_TRADERS, p_entry=P_ENTRY,
        atr_len=ATR_LEN, max_hold=MAX_HOLD, cost_per_side=COST_SIDE, headline=dict(k_target=K_TARGET, ratio=ratio), data="SPY (Yahoo, adjusted), ^IRX for cash"),
        benchmark=dict(total_return=bh_total, cagr=bh_cagr, max_drawdown=bh_mdd, pos_months=float((bh_mret > 0).mean())))

    sweep = []
    for sweep_ratio in SWEEP_RATIOS:
        s = simulate(md, N_TRADERS, sweep_ratio, seed=seed)
        st = trade_stats(s.tr_ret); st.update(ratio=sweep_ratio, median_trader_total=float(np.median(s.final) - 1),
            pct_beat_voo=float((s.final - 1 > bh_total).mean()), pct_in_market=float(s.pct_in_market),
            pct_exit_target=float((s.tr_code == 1).mean()), pct_exit_stop=float((s.tr_code == 0).mean()),
            pct_exit_time=float((s.tr_code == 2).mean()))
        sweep.append(st); print("ratio", sweep_ratio, f"win rate {st['win_rate']:.4f}", flush=True)
    res["sweep"] = sweep

    S = simulate(md, N_TRADERS, ratio, seed=seed, keep_curves=True)
    fin = S.final; tot = fin - 1; cagr = fin ** (1 / years) - 1
    order = np.argsort(-fin); top = order[: N_TRADERS // 100]; med = order[N_TRADERS // 2]
    pooled = trade_stats(S.tr_ret)
    tw = S.wins / np.maximum(S.trades, 1)
    streak = longest_streak(S.mon)
    mret = np.diff(np.concatenate([np.ones((N_TRADERS, 1), np.float32), S.mon], axis=1), axis=1) / np.concatenate([np.ones((N_TRADERS, 1), np.float32), S.mon[:, :-1]], axis=1)

    def trader(i):
        m = S.tr_path == i; st = trade_stats(S.tr_ret[m])
        st.update(total_return=float(tot[i]), cagr=float(cagr[i]), max_drawdown=float(S.mdd[i]), pos_months=float((mret[i] > 0).mean()),
                  longest_win_month_streak=int(streak[i])); return st
    res["demoA_pooled"] = pooled
    res["demoA_pooled"].update(pct_exit_target=float((S.tr_code == 1).mean()), pct_exit_stop=float((S.tr_code == 0).mean()),
                               pct_exit_time=float((S.tr_code == 2).mean()), pct_in_market=float(S.pct_in_market))
    res["demoA_median_trader"] = trader(int(med)); res["demoA_median_trader"]["rank"] = int(N_TRADERS // 2)
    res["demoB"] = dict(
        pct_beat_voo_total_return=float((tot > bh_total).mean()), n_beat_voo=int((tot > bh_total).sum()),
        pct_profitable=float((tot > 0).mean()), median_total_return=float(np.median(tot)), median_cagr=float(np.median(cagr)),
        p05_total=float(np.percentile(tot, 5)), p95_total=float(np.percentile(tot, 95)),
        best_trader=trader(int(order[0])), worst_trader=trader(int(order[-1])),
        top1pct_mean_total=float(tot[top].mean()), top1pct_min_total=float(tot[top].min()),
        top1pct_mean_win_rate=float(tw[top].mean()), all_mean_win_rate=float(tw.mean()),
        top1pct_mean_trade_win_rate_note="per-trader share of trades that were winners",
        pct_streak_ge6=float((streak >= 6).mean()), pct_streak_ge12=float((streak >= 12).mean()),
        pct_streak_ge18=float((streak >= 18).mean()), pct_streak_ge24=float((streak >= 24).mean()),
        n_streak_ge12=int((streak >= 12).sum()), n_streak_ge24=int((streak >= 24).sum()), max_streak=int(streak.max()),
        pct_pos_months_median=float(np.median((mret > 0).mean(axis=1))), benchmark_pos_months=float((bh_mret > 0).mean()),
        n_months=int(S.mon.shape[1]))
    h1 = S.mon.shape[1] // 2; mid = S.mon[:, h1 - 1].astype(float); end = S.mon[:, -1].astype(float)
    f1 = mid - 1; f2 = end / mid - 1; t1 = np.argsort(-f1)[: N_TRADERS // 100]
    res["persistence"] = dict(split_date=str(idx[S.month_end[h1 - 1]].date()), top1_first_half_mean=float(f1[t1].mean()),
        top1_second_half_mean=float(f2[t1].mean()), all_second_half_mean=float(f2.mean()),
        pct_of_top1_beating_all_median_second_half=float((f2[t1] > np.median(f2)).mean()),
        bh_second_half=float(bh[-1] / bh_me[h1 - 1] - 1))
    sens = {}
    for cs in [0.0, 0.0005]:
        s = simulate(md, 2000, ratio, seed=seed, cost=cs)
        st = trade_stats(s.tr_ret); sens[f"{cs*1e4:.0f}bps_per_side"] = dict(win_rate=st["win_rate"], expectancy=st["expectancy"],
            median_total=float(np.median(s.final) - 1), pct_beat_voo=float((s.final - 1 > bh_total).mean()))
    res["cost_sensitivity_2000_traders"] = sens
    cd = np.asarray(S.curve_days)
    plot = dict(curves=S.curves, dates=idx[cd], bh=bh[cd], final=fin, top=top, med=int(med), streak=streak)
    return res, plot


def compare(ours: dict, ref: dict) -> list[tuple[str, object, object]]:
    """Every leaf that differs between two results.json dicts (the run timestamp excluded)."""
    out = []

    def walk(a, b, p):
        if isinstance(a, dict):
            for k in a:
                if k != "run":
                    walk(a[k], b.get(k) if isinstance(b, dict) else None, f"{p}.{k}")
        elif isinstance(a, list):
            for i, (x, y) in enumerate(zip(a, b)):
                walk(x, y, f"{p}[{i}]")
        elif a != b:
            out.append((p, a, b))
    walk(ref, ours, "")
    return out


# ---- the framework's verdict on Episode 0's headline rules ------------------------------------------------------

def verdict(md, n_twins: int = N_TRADERS, seed: int = SEED, costs: CostSpec | None = None,
            ratio: float = HEADLINE["ratio"]) -> dict:
    strat = RandomEntries(exits=exits(ratio), p=P_ENTRY, seed=seed + 1,
                          name=f"Episode 0 headline rules, dice-roll entries ({ratio:g}:1 stop:target)")
    cfg = RunConfig("SPY", START, END, n_twins=n_twins, seed=seed, cash="IRX", costs=costs or CostSpec())
    bench = benchmark.buy_and_hold(md)     # window starts 2006, before VOO exists: SPY throughout (D5)
    return results.evaluate(strat, md, bench, cfg)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ep00", description=__doc__.splitlines()[0])
    ap.add_argument("job", choices=["reproduce", "verdict"])
    ap.add_argument("--out", default="out/ep00")
    ap.add_argument("--compare", help="a reference results.json to diff the reproduction against")
    ap.add_argument("--twins", type=int, default=N_TRADERS)
    ap.add_argument("--seed", type=int, default=SEED, help=f"random seed (default {SEED}, the episode's)")
    ap.add_argument("--ratio", type=float, default=HEADLINE["ratio"],
                    help="headline stop:target ratio, e.g. 3 for a stop 3x the target (default 5, the episode's)")
    ap.add_argument("--charts", action="store_true", help="reproduce: the episode's six figures; verdict: the four verdict charts")
    ap.add_argument("--refresh", action="store_true", help="re-download the data")
    a = ap.parse_args(argv)
    if a.ratio <= 0:
        ap.error("--ratio must be positive")
    if (a.seed, a.ratio) != (SEED, HEADLINE["ratio"]):
        print(f"note: seed {a.seed}, ratio {a.ratio:g}:1 differ from the episode's ({SEED}, {HEADLINE['ratio']:g}:1), "
              "so the numbers will differ from the video. That's the point: check whether the conclusion holds.")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    md = market(a.refresh)
    if a.job == "reproduce":
        res, plot = reproduce(md, a.seed, a.ratio)
        (out / "ep00_reproduced.json").write_text(json.dumps(res, indent=1))
        if a.charts:
            import ep00_charts
            for p in ep00_charts.all_figures(res, plot, out):
                print("chart", p)
        if a.compare:
            diffs = compare(res, json.loads(Path(a.compare).read_text()))
            print(f"differences vs {Path(a.compare).name}: {len(diffs)}")
            for p, x, y in diffs[:20]:
                print(f"  {p}: reference={x} ours={y}")
    else:
        res = verdict(md, a.twins, a.seed, ratio=a.ratio)
        results.write_json(res, out / "ep00_results.json")
        st = res["stamps"]
        print(f"beats chance: {st['beats_chance']['passed']} (percentile {st['beats_chance']['percentile']:.1f})"
              f" | beats VOO: {st['beats_voo']['passed']} | beats real-world odds: {st['beats_real_world_odds']['passed']}")
        if a.charts:
            from baserate.framework import charts
            for p in charts.all_charts(res, out, title="Episode 0 headline rules"):
                print("chart", p)


if __name__ == "__main__":
    main()
