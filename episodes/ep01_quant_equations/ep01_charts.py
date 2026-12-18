"""Episode 1's figures, drawn from a run's JSON files plus the few curves ``ep01.chart_data`` recomputes.

    python -m baserate.framework run ep01 charts         # after run, kelly and benford

Titles that state a result are computed from the numbers, so a run with another seed or more data gets honest labels.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402

FONTS = Path(__file__).resolve().parents[2] / "baserate" / "brand" / "fonts"
BG, FG, GREY, CYAN, AMBER, RED = "#020B1F", "#FFFFFF", "#8A94A8", "#12A5E0", "#F5A524", "#E5484D"
STYLE = {"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": FG,
         "axes.labelcolor": FG, "xtick.color": FG, "ytick.color": FG, "axes.edgecolor": GREY,
         "font.family": "Inter Regular", "font.size": 14, "axes.spines.top": False, "axes.spines.right": False,
         "axes.grid": True, "grid.color": "#1B2A47", "grid.linewidth": 0.8, "legend.frameon": False}


def _pct(x, d=0):
    return f"{x * 100:+,.{d}f}%"


def _nth(x: float) -> str:
    n = int(round(x))
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def all_figures(run: dict, kelly: dict, benford: dict, curves: dict, out_dir) -> list[Path]:
    for f in ("Inter-Regular.ttf", "Inter-Bold.ttf", "Inter-SemiBold.ttf"):
        fm.fontManager.addfont(str(FONTS / f))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    m = run["meta"]
    foot = (f"BaseRateHQ  |  Yahoo daily (adjusted) to {m['end']}, {m['cost_per_side'] * 1e4:g} bps/side, "
            f"{m['n_twins']:,} twins, seed {m['seed']}  |  Education only  |  github.com/baseratehq/baserate")
    paths = []

    def save(fig, name):
        fig.text(0.5, -0.03, foot, ha="center", color=GREY, fontsize=9)
        p = out / name
        fig.savefig(p, dpi=150, bbox_inches="tight")
        plt.close(fig)
        paths.append(p)

    R = run["results"]
    with plt.rc_context(STYLE):
        # 1. Kalman and its EMA control
        d = np.asarray(curves["dates"], dtype="datetime64[D]")
        fig, ax = plt.subplots(figsize=(12, 6.5))
        ax.plot(d, curves["buy_hold"], color=GREY, lw=1.6, label="Buy and hold SPY")
        ax.plot(d, curves["kalman"], color=CYAN, lw=3.2, label="Kalman filter rule (q/r 0.01)")
        ax.plot(d, curves["ema"], color=AMBER, lw=1.4, ls="--", label="20-day moving average, same rule")
        ax.set_yscale("log")
        ax.set_ylabel("Growth of $1 (log scale)")
        diff = run["diagnostics"]["kalman_vs_ema_bars_that_differ"]
        same = "identical" if all(v == 0 for v in diff.values()) else "nearly identical"
        ax.set_title(f"The Kalman filter rule and a moving average: {same} trades", loc="left", fontsize=18,
                     fontfamily="Inter Bold", fontweight=700)
        ax.legend(loc="upper left")
        save(fig, "fig1_kalman_is_an_ema.png")

        # 2. Default rules on SPY (and the pairs) against their twins
        panels = [("SPY", "Kalman, q/r 0.01", "Kalman"), ("SPY", "Hurst, window 128, band 0.05", "Hurst"),
                  ("SPY", "Entropy filter on buy-and-hold, window 60, 50th pct", "Entropy filter"),
                  ("SPY", "Hawkes calm filter, k 2", "Hawkes calm filter"),
                  ("pairs", "Pairs KO/PEP, entry 2, lookback 252", "OU pairs, KO/PEP"),
                  ("pairs", "Pairs GDX/GLD, entry 2, lookback 252", "OU pairs, GDX/GLD")]
        fig, axs = plt.subplots(2, 3, figsize=(15, 8.5))
        for ax, (blk, name, label) in zip(axs.flat, panels):
            v = R[blk][name]
            h = v["twins"]["histogram"]
            e = np.asarray(h["edges"])
            ax.bar(e[:-1], h["counts"], width=np.diff(e), align="edge", color=GREY, alpha=0.6)
            p95 = v["twins"]["total_return"]["p95"]
            ax.axvline(p95, color=GREY, ls=":", lw=1.5)
            ax.axvline(h["strategy"], color=CYAN, lw=3)
            pct = v["twins"]["strategy_percentile"]
            ax.set_title(f"{label}: {_nth(pct)} percentile", loc="left", fontsize=14, fontfamily="Inter Bold", fontweight=700,
                         color=CYAN if pct >= 95 else FG)
            ax.set_yticks([])
            ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x * 100:,.0f}%"))
            ax.tick_params(labelsize=10)
        fig.suptitle(f"Each rule (blue line) against {m['n_twins']:,} twins with its own trades in random order. "
                     "Dotted: the 95th percentile.", x=0.06, ha="left", fontsize=15)
        fig.tight_layout()
        save(fig, "fig2_rules_vs_their_twins.png")

        # 3. Every frozen variant's percentile
        groups = [("Kalman", lambda n: n.startswith("Kalman")), ("Hurst", lambda n: n.startswith("Hurst")),
                  ("Entropy", lambda n: n.startswith("Entropy")), ("Hawkes", lambda n: n.startswith("Hawkes")),
                  ("OU pairs", lambda n: n.startswith("Pairs"))]
        fig, ax = plt.subplots(figsize=(12, 6.5))
        rng = np.random.default_rng(0)
        for gi, (g, test) in enumerate(groups):
            xs = [(blk, v["twins"]["strategy_percentile"]) for blk, vs in R.items() for n, v in vs.items()
                  if test(n) and "stamps" in v and v.get("planned", True)]
            for blk, pc in xs:
                ax.scatter(gi + rng.uniform(-0.28, 0.28), pc, s=34, color=CYAN if pc >= 95 else GREY,
                           alpha=0.9 if pc >= 95 else 0.55, edgecolor="none")
        ax.axhline(95, color=AMBER, lw=1.6)
        ax.text(len(groups) - 0.55, 93.5, "beats chance (95th)", color=AMBER, ha="right", va="top", fontsize=12)
        ax.set_xticks(range(len(groups)), [g for g, _ in groups])
        ax.set_ylim(0, 100)
        ax.set_ylabel("Percentile among its twins")
        fp = run["forking_paths"]["frozen"]
        ax.set_title(f"{fp['tested']} settings tested, {fp['passed']} beat chance. Luck alone: about "
                     f"{fp['expected_by_luck']:.0f}.", loc="left", fontsize=18, fontfamily="Inter Bold", fontweight=700)
        save(fig, "fig3_every_setting.png")

        # 4. Hawkes: drawdowns
        hd = run["diagnostics"]["hawkes_drawdown"]
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={"width_ratios": [2.2, 1]})
        a1.fill_between(d, curves["dd_buy_hold"], 0, color=GREY, alpha=0.45, lw=0, label="Buy and hold SPY")
        a1.fill_between(d, curves["dd_hawkes"], 0, color=CYAN, alpha=0.8, lw=0, label="Hawkes calm filter (k 2)")
        a1.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x * 100:.0f}%"))
        a1.set_ylabel("Below the previous peak")
        a1.legend(loc="lower left")
        k2 = hd["k 2"]
        tw = k2["twins_max_drawdown"]
        names = ["Buy and hold", "Twins (median)", "Hawkes filter"]
        vals = [hd["buy_and_hold"]["max_drawdown"], tw["p50"], k2["max_drawdown"]]
        a2.barh(names, vals, color=[GREY, GREY, CYAN])
        for i, v in enumerate(vals):
            a2.text(v - 0.01, i, f"{v * 100:.0f}%", va="center", ha="right", fontsize=13)
        a2.set_xlim(min(vals) * 1.25, 0)
        a2.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x * 100:.0f}%"))
        a2.set_title("Worst drawdown", loc="left", fontsize=14)
        a1.text(0.99, 0.04, "FOUND AFTER THE TEST. NOT ONE OF THE FROZEN STAMPS.", transform=a1.transAxes, ha="right",
                va="bottom", color=AMBER, fontsize=11)
        fig.suptitle(f"Stepping aside after shock clusters: worst drawdown {k2['max_drawdown'] * 100:.0f}%, "
                     f"total return {_pct(k2['total_return'])} (buy and hold {_pct(hd['buy_and_hold']['total_return'])})",
                     x=0.06, ha="left", fontsize=16, fontfamily="Inter Bold", fontweight=700)
        fig.tight_layout()
        save(fig, "fig4_hawkes_drawdowns.png")

        # 5. Kelly cold open: the guru's bet at a coin-flip win rate
        co = kelly["cold_open"]
        fig, ax = plt.subplots(figsize=(12, 6.5))
        n = np.arange(0, 51)                 # long enough for the 70% claim's ~45 trades to 99% gone
        for (claim, v), col in zip(co.items(), (RED, AMBER)):
            ax.plot(n, np.exp(v["growth_per_bet"] * n), color=col, lw=3,
                    label=f"Claimed {claim} win rate: bet {v['kelly_bet'] * 100:.0f}% a trade")
        ax.set_yscale("log")
        ax.set_ylim(1e-3, 1.5)
        ax.axhline(0.01, color=GREY, ls=":", lw=1.5)
        ax.text(22, 0.0115, "99% of the account gone", color=GREY, ha="center", va="bottom", fontsize=12)
        for (claim, v), col in zip(co.items(), (RED, AMBER)):
            k = v["bets_to_lose_99pct"]
            ax.scatter([k], [0.01], color=col, s=60, zorder=5)
            ax.annotate(f"~{k:.0f} trades", (k, 0.01), xytext=(0, -22), textcoords="offset points", ha="center",
                        color=col, fontsize=12)
        ax.set_xlabel("Trades, at a 48.2% real win rate (typical path)")
        ax.set_ylabel("Account (start = 1, log scale)")
        ax.set_title("Kelly on a claimed win rate, traded at the real one", loc="left", fontsize=18, fontfamily="Inter Bold", fontweight=700)
        ax.legend(loc="lower left")
        save(fig, "fig5_kelly_cold_open.png")

        # 6. Kelly with a known edge
        sim = kelly["known_edge_simulation"]
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={"width_ratios": [1.6, 1]})
        for lam, col in (("1", RED), ("0.25", CYAN)):
            lp = np.asarray(curves["kelly_paths"][lam])
            for row in lp:
                a1.plot(np.exp(row), color=col, alpha=0.12, lw=0.8)
            a1.plot([], [], color=col, lw=3, label=f"{lam} x Kelly")
        a1.set_yscale("log")
        a1.set_xlabel("Bets")
        a1.set_ylabel("Account (log scale)")
        a1.legend(loc="upper left")
        a1.set_title(f"A real {sim['p'] * 100:.0f}% edge at even money, {len(lp)} paths each", loc="left", fontsize=14)
        labs = list(sim["results"])
        x = np.arange(len(labs))
        a2.bar(x - 0.2, [sim["results"][k]["share_ever_halved"] for k in labs], 0.4, color=CYAN, label="simulated")
        a2.bar(x + 0.2, [sim["results"][k]["theory"] for k in labs], 0.4, color=GREY, label="theory")
        a2.set_xticks(x, labs)
        a2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v * 100:.0f}%"))
        a2.set_title("Share of accounts that ever halve", loc="left", fontsize=14)
        a2.legend()
        full = sim["results"]["1 Kelly"]["share_ever_halved"]
        fig.suptitle(f"Even with a known edge, full Kelly halves the account {full * 100:.0f}% of the time",
                     x=0.06, ha="left", fontsize=17, fontfamily="Inter Bold", fontweight=700)
        fig.tight_layout()
        save(fig, "fig6_kelly_known_edge.png")

        # 7. Benford
        fig, ax = plt.subplots(figsize=(12, 6.5))
        dig = np.arange(1, 10)
        ax.bar(dig - 0.2, benford["observed"], 0.4, color=CYAN, label="SPY daily volume")
        ax.bar(dig + 0.2, benford["expected"], 0.4, color=GREY, label="Benford's law")
        ax.set_xticks(dig)
        ax.set_xlabel("First digit")
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v * 100:.0f}%"))
        ax.legend()
        ax.set_title(f"Benford's law on {benford['n']:,} days of SPY volume: {benford['verdict']} "
                     f"(MAD {benford['mad']:.3f})", loc="left", fontsize=17, fontfamily="Inter Bold", fontweight=700)
        save(fig, "fig7_benford.png")
    return paths
