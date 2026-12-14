"""baserate.framework.charts — the four standard charts, in the channel's brand style, from real results only.

Every chart here is drawn from an ``evaluate`` result: never from ``brand.example_data``, always with
``example=False``, and always with the real data source and costs in the footer. Accounts are shown growing
from $10,000.

1. spaghetti     twins (grey), strategy (amber), benchmark (blue), log scale
2. vs benchmark  strategy vs buy-and-hold, with the drawdown strip and stat panel
3. distribution  twins' final returns, with the strategy and the 95th / 97th percentile cut-offs
4. verdict card  the three stamps and the number behind each
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

START_CAPITAL = 10_000.0


def _brand():
    from ..brand import brand          # sets the global matplotlib style, so import only when drawing
    return brand


def _labels(res: dict) -> dict:
    m = res["meta"]
    bench = res["benchmark"]["ticker"]
    bench_label = "SPY (VOO stand-in)" if bench == "SPY" else f"{bench} (buy & hold)"
    c = m["costs"]
    cost_txt = (f"Costs: max({c['flat_bps_per_side']:g} bps, cost model) per side" if c["use_model"]
                else f"Costs: {c['flat_bps_per_side']:g} bps per side")
    if c.get("multiplier", 1) != 1:
        cost_txt += f" x{c['multiplier']:g}"
    src = f"Source: {m['ticker']} daily, Yahoo (adjusted) · {m['first_day'][:4]}–{m['last_day'][:4]}"
    return dict(bench=bench_label, bench_short=bench, costs=cost_txt, source=src)


def _years(md, days):
    return np.array([(md.index[d] - md.index[0]).days / 365.25 for d in days])


def spaghetti(res: dict, path, title: str | None = None) -> Path:
    b = _brand(); e = res["_engine"]; md, S, Tw, bench = e["md"], e["strategy"], e["twins"], e["bench"]
    lab = _labels(res)
    d = dict(t=_years(md, S.curve_days), paths=START_CAPITAL * Tw.curves.astype(float),
             claim=START_CAPITAL * S.curves[0].astype(float), voo=START_CAPITAL * bench.curve[S.curve_days],
             pct=res["stamps"]["beats_chance"]["percentile"])
    n = Tw.curves.shape[0]
    return Path(b.spaghetti_plot(d, str(path), title=title or f"{n:,} random-entry twins vs. the strategy",
                                 subtitle=f"{n:,} twins: same market, same exits, same costs. Only the entries are random.",
                                 source=lab["source"], example=False, costs=lab["costs"], bench_label=lab["bench"]))


def vs_benchmark(res: dict, path, title: str | None = None) -> Path:
    b = _brand(); e = res["_engine"]; md, S, bench = e["md"], e["strategy"], e["bench"]
    lab = _labels(res)
    days = np.arange(len(md))
    d = dict(t=_years(md, days), claim=START_CAPITAL * S.daily[0], voo=START_CAPITAL * bench.curve,
             trades=int(S.trades[0]), fees=0.0)
    note = f"{lab['costs']} · {res['strategy']['entries']:,} entries · {res['strategy']['pct_in_market']*100:.0f}% of days in the market"
    return Path(b.equity_vs_voo(d, str(path), title=title or f"Strategy vs. {res['benchmark']['ticker']}, after costs",
                                subtitle="Same account, same period. Strategy after trading costs; buy & hold pays only its fund fee. Log scale.",
                                source=lab["source"], example=False, fee_note=note, bench_label=lab["bench"],
                                gap_label=f"GAP VS {lab['bench_short']}"))


def distribution(res: dict, path, title: str | None = None) -> Path:
    b = _brand(); e = res["_engine"]; Tw = e["twins"]
    lab = _labels(res)
    tw = (Tw.final - 1) * 100
    s = res["strategy"]["total_return"] * 100
    p95, p97 = np.percentile(tw, [95, 97])
    W, H = 1920, 1080
    fig, ax = b.canvas(W, H)
    b._frame(fig, ax, title or "Where the strategy lands among its twins",
             f"Final return after costs, {len(tw):,} random-entry twins. Stamp 1 needs the 95th percentile; stamp 3 the 97th.",
             lab["source"], False, b.GITHUB_PLACEHOLDER, extra=None)
    pa = b.sub_axes(fig, 96, 210, 1728, 660)
    pa.hist(tw, bins=80, color=b.CHANCE, alpha=0.75, lw=0)
    b.style_axes(pa, log=False, ylabel=None)
    pa.set_yticklabels([])
    top = pa.get_ylim()[1]
    for x, col, name, ls, y, ha in ((p95, b.MUTED, "95th pct", (0, (5, 4)), 0.80, "left"),
                                    (p97, b.TEXT, "97th pct", (0, (2, 3)), 0.64, "left"),
                                    (s, b.CLAIM, "STRATEGY", "-", 0.97, "left")):
        pa.axvline(x, color=col, lw=(3.2 if name == "STRATEGY" else 2.0) * b._PT_PER_PX, ls=ls, zorder=5)
        pad = " " if ha == "left" else ""
        tail = " " if ha == "right" else ""
        pa.text(x, top * y, f"{pad}{name}{tail}\n{pad}{x:+.0f}%{tail}", color=col, va="top", ha=ha, zorder=6,
                bbox=dict(facecolor=b.BG, edgecolor="none", pad=2, alpha=0.9),
                fontproperties=b.fp("monobold" if name == "STRATEGY" else "mono", 22))
    pa.xaxis.set_major_formatter(b.FuncFormatter(lambda v, _: f"{v:+.0f}%"))
    for t in pa.get_xticklabels():
        t.set_fontproperties(b.fp("mono", 22))
    pct = res["stamps"]["beats_chance"]["percentile"]
    b.T(ax, 96, 952, f"The strategy beats {pct:.1f}% of its twins (p = {res['stamps']['beats_chance']['p_value']:.3f}).",
        "semibold", 34, b.TEXT)
    return Path(b.save(fig, str(path)))


def verdict_card(res: dict, path, title: str) -> Path:
    b = _brand(); st = res["stamps"]; lab = _labels(res)
    pct = st["beats_chance"]["percentile"]
    checks = {c["name"]: c for c in st["beats_voo"]["checks"]}
    failed = [k for k, c in checks.items() if not c["passed"]]
    s_tot, b_tot = res["strategy"]["total_return"], res["benchmark"]["total_return"]
    n_ok = len(checks) - len(failed)
    stand_in = " · SPY stands in" if res["benchmark"]["ticker"] == "SPY" else ""
    cards = [
        dict(ok=st["beats_chance"]["passed"], stat=f"{pct:.1f}th pct", caption="needs the 95th or above"),
        dict(ok=st["beats_voo"]["passed"], stat=f"{s_tot*100:+.0f}% vs {b_tot*100:+.0f}%",
             caption=f"{n_ok} of {len(checks)} checks pass{stand_in}"),
        dict(ok=st["beats_real_world_odds"]["passed"], stat=f"{pct:.1f}th pct", caption="needs the top 3% (97th)"),
    ]
    n_pass = sum(c["ok"] for c in cards)
    m = res["meta"]
    sub = f"{m['first_day'][:4]}–{m['last_day'][:4]} · after costs · {m['n_twins']:,} random-entry twins"
    return Path(b.verdict_card(str(path), title, sub, cards, f"{n_pass} of 3 stamps.", example=False,
                               source=lab["source"]))


def all_charts(res: dict, out_dir, title: str) -> list[Path]:
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    return [spaghetti(res, out / "spaghetti.png"), vs_benchmark(res, out / "vs_benchmark.png"),
            distribution(res, out / "distribution.png"), verdict_card(res, out / "verdict_card.png", title)]
