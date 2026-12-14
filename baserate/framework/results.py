"""baserate.framework.results — run a strategy through all three tests and write results.json.

``evaluate`` is the one call an episode makes: strategy in, the full verdict out. The returned dict is what
gets written to ``results.json``; the engine results ride along under a private key for the charts and are
never serialised.

results.json holds no absolute paths and no market data — only results computed from it.
"""
from __future__ import annotations

import datetime as dt
import json
import platform
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from . import engine, robustness, verdict
from .benchmark import Benchmark
from .data import MarketData
from .strategy import CostSpec, RunConfig, check_no_lookahead
from .twins import SignalEntries, TwinEntries, calibrate


def trade_stats(tr: np.ndarray) -> dict:
    tr = np.asarray(tr, float)
    if len(tr) == 0:
        return dict(n_trades=0)
    w, lo = tr[tr > 0], tr[tr <= 0]
    out = dict(n_trades=int(len(tr)), win_rate=float(len(w) / len(tr)), expectancy=float(tr.mean()),
               avg_win=float(w.mean()) if len(w) else None, avg_loss=float(lo.mean()) if len(lo) else None)
    if len(w) and len(lo) and lo.mean() < 0:
        out["payoff"] = float(w.mean() / -lo.mean())
        out["breakeven_win_rate"] = float(-lo.mean() / (w.mean() - lo.mean()))
    if len(tr) > 2 and tr.std(ddof=1) > 0:
        out["t_stat"] = float(tr.mean() / (tr.std(ddof=1) / np.sqrt(len(tr))))
    return out


def evaluate(strategy, md: MarketData, bench: Benchmark, cfg: RunConfig, curve_step: int = 5) -> dict:
    check_no_lookahead(strategy, md)
    sig = strategy.signals(md)
    if not sig.index.equals(md.index):
        raise ValueError("strategy signals must be indexed exactly like the MarketData window")
    sig = sig.to_numpy(np.int8)
    costs = cfg.costs
    years = (md.index[-1] - md.index[0]).days / 365.25

    S = engine.run(md, 1, SignalEntries(sig), strategy.exits, costs, record_daily=(0,), curve_step=curve_step)
    cal = calibrate(int(S.entries[0]), int(S.flat_bars[0]), int(S.long_entries[0]))
    Tw = engine.run(md, cfg.n_twins, TwinEntries(cfg.n_twins, cal.p, cal.p_long, seed=cfg.seed), strategy.exits,
                    costs, record_daily=(), curve_step=curve_step)

    s_total = float(S.final[0] - 1)
    tw_total = Tw.final - 1
    rb = robustness.all_checks(md, sig, strategy.exits, costs, S.daily[0], bench, cfg.split_date)
    st = verdict.stamps(s_total, tw_total, rb["checks"])

    q = lambda a, p: float(np.percentile(a, p))
    res = dict(
        meta=dict(strategy=strategy.name, ticker=md.ticker, first_day=str(md.index[0].date()),
                  last_day=str(md.index[-1].date()), trading_days=len(md), years=round(years, 2),
                  exits=asdict(strategy.exits), costs=asdict(costs), n_twins=cfg.n_twins, seed=cfg.seed,
                  data=md.meta, benchmark_ticker=bench.ticker, lookahead_check="passed",
                  run=dt.datetime.now().isoformat(timespec="seconds")),
        strategy=dict(total_return=s_total, cagr=float(S.final[0] ** (1 / years) - 1),
                      max_drawdown=float(S.mdd[0]), pct_in_market=float(S.pct_in_market),
                      entries=int(S.entries[0]), **trade_stats(S.tr_ret)),
        benchmark=dict(ticker=bench.ticker, total_return=bench.total_return,
                       cagr=float((1 + bench.total_return) ** (1 / years) - 1),
                       max_drawdown=float((bench.curve / np.maximum.accumulate(np.maximum(bench.curve, 1.0)) - 1).min())),
        twins=dict(n=cfg.n_twins, calibration=asdict(cal),
                   total_return={f"p{p}": q(tw_total, p) for p in (5, 50, 95, 97)},
                   share_beating_strategy=float(np.mean(tw_total > s_total)),
                   trades_p5_p50_p95=[q(Tw.trades, p) for p in (5, 50, 95)],
                   pct_in_market=float(Tw.pct_in_market), pooled=trade_stats(Tw.tr_ret)),
        robustness=dict(split_date=rb["split_date"], checks=[c.to_dict() for c in rb["checks"]]),
        stamps=st,
        versions=_versions(),
    )
    res["_engine"] = dict(strategy=S, twins=Tw, bench=bench, md=md)
    return res


def _versions() -> dict:
    import importlib.metadata as im
    v = {"python": platform.python_version()}
    for pkg in ("numpy", "pandas", "yfinance", "matplotlib"):
        try:
            v[pkg] = im.version(pkg)
        except im.PackageNotFoundError:
            v[pkg] = None
    from .. import __version__
    v["baserate"] = __version__
    return v


def _clean(x):
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items() if not str(k).startswith("_")}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    if isinstance(x, float) and not np.isfinite(x):
        return None
    if isinstance(x, (pd.Timestamp, dt.date)):
        return str(x)
    return x


def write_json(res: dict, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_clean(res), indent=1))
    return path
