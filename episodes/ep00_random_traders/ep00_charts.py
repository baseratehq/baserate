"""Episode 0's six on-screen figures, drawn from a reproduction (``ep00.reproduce``).

    python -m baserate.framework run ep00 reproduce --charts

The look matches the episode. Titles that state a result are computed from the numbers, so a run with another seed
or stop:target ratio gets honest labels rather than the episode's.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402

FONTS = Path(__file__).resolve().parents[2] / "baserate" / "brand" / "fonts"
BG, FG, GREY, CYAN, AMBER = "#020B1F", "#FFFFFF", "#8A94A8", "#12A5E0", "#F5A524"
STYLE = {"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": FG,
         "axes.labelcolor": FG, "xtick.color": FG, "ytick.color": FG, "axes.edgecolor": GREY, "font.family": "Inter Regular",
         "font.size": 15, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
         "grid.color": "#1B2A47", "grid.linewidth": 0.8}


def _pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def _a(word):
    """The article for a number read aloud: "an 85%", "an 11%", "a 72%"."""
    return "an" if word.startswith("8") or word[:2] in ("11", "18") and not word[2:3].isdigit() else "a"


def all_figures(R: dict, plot: dict, out_dir) -> list[Path]:
    """Write fig1..fig6 to ``out_dir`` and return their paths."""
    for f in ("Inter-Regular.ttf", "Inter-Bold.ttf", "Inter-SemiBold.ttf"):
        fm.fontManager.addfont(str(FONTS / f))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cur, bh, fin, top, med, streak = (plot[k] for k in ("curves", "bh", "final", "top", "med", "streak"))
    dates = np.asarray(plot["dates"], dtype="datetime64[D]")
    n = cur.shape[0]
    m = R["meta"]
    ratio = m["headline"]["ratio"]
    y0, y1, split = m["first_day"][:4], m["last_day"][:4], R["persistence"]["split_date"][:4]
    foot = (f"BaseRateHQ  |  SPY as VOO stand-in, {y0}-{y1}, {m['cost_per_side'] * 1e4:g} bps/side costs, seed {m['seed']}"
            "  |  Education only  |  github.com/baseratehq/baserate")
    paths = []

    def save(fig, name):
        fig.text(0.5, -0.02, foot, ha="center", color=GREY, fontsize=10)
        p = out / name
        fig.savefig(p, dpi=150, bbox_inches="tight")
        plt.close(fig)
        paths.append(p)

    with plt.rc_context(STYLE):
        # 1. Win rate vs stop:target ratio
        sw = R["sweep"]
        fig, ax = plt.subplots(figsize=(13, 7.3))
        ratios = [s["ratio"] for s in sw]
        wr = [s["win_rate"] * 100 for s in sw]
        be = [s["breakeven_win_rate"] * 100 for s in sw]
        xs = np.arange(len(sw))
        ax.bar(xs, wr, color=[AMBER if r == ratio else GREY for r in ratios], width=0.6)
        ax.plot(xs, be, color=CYAN, marker="o", lw=2,
                label="Break-even win rate (what you'd need just to cover the losers)")
        for x, w in zip(xs, wr):
            ax.text(x, w + 1.2, f"{w:.0f}%", ha="center", fontfamily="Inter Bold", fontweight=700)
        ax.set_xticks(xs)
        ax.set_xticklabels([f"{r:g}:1" for r in ratios])
        ax.set_ylim(0, 105)
        ax.set_xlabel(f"Stop distance : target distance (target fixed at {m['headline']['k_target']:g} ATR)")
        ax.set_ylabel("Win rate of random entries (%)")
        ax.set_title("Same random entries. Only the exit changed.", loc="left", fontfamily="Inter Bold", fontweight=700, fontsize=22)
        ax.legend(loc="lower right", frameon=False, fontsize=12)
        ax.grid(axis="x", visible=False)
        save(fig, "fig1_winrate_sweep.png")

        # 2. Median trader vs buy and hold
        md_t, b = R["demoA_median_trader"], R["benchmark"]
        fig, ax = plt.subplots(figsize=(13, 7.3))
        ax.plot(dates, bh, color=CYAN, lw=3, label="Buy and hold VOO (SPY total return)")
        ax.plot(dates, cur[med], color=AMBER, lw=3, label=f"Typical random trader ({_pct(md_t['win_rate'])} win rate)")
        ax.set_yscale("log")
        ax.set_ylabel("Growth of $1 (log scale)")
        ax.legend(frameon=False, loc="upper left", fontsize=13)
        behind = md_t["total_return"] < b["total_return"]
        wr_txt = _pct(md_t["win_rate"])
        ax.set_title(f"{_a(wr_txt).capitalize()} {wr_txt} win rate. " + ("Still behind doing nothing." if behind
                     else "Ahead of doing nothing."), loc="left", fontfamily="Inter Bold", fontweight=700, fontsize=22)
        ax.text(0.99, 0.05, f"Random trader: {_pct(md_t['total_return'])} total, {_pct(md_t['cagr'], 1)}/yr\n"
                f"VOO proxy: {_pct(b['total_return'])} total, {_pct(b['cagr'], 1)}/yr",
                transform=ax.transAxes, ha="right", fontsize=13, color=FG)
        save(fig, "fig2_demoA_median_vs_voo.png")

        # 3 and 4. All traders + top 1% + buy and hold; then the top 1% alone
        db = R["demoB"]
        x = np.arange(cur.shape[1])
        years = dates.astype("datetime64[Y]")
        tick = [j for j in range(1, len(x)) if years[j] != years[j - 1] and int(str(years[j])) % 4 == 2]

        def spaghetti(show_all, name, title):
            fig, ax = plt.subplots(figsize=(13, 7.3))
            if show_all:
                ax.add_collection(LineCollection([np.column_stack([x, cur[i]]) for i in range(n)],
                                                 colors=GREY, linewidths=0.4, alpha=0.05))
            ax.add_collection(LineCollection([np.column_stack([x, cur[i]]) for i in top], colors=AMBER,
                                             linewidths=0.9, alpha=0.55 if show_all else 0.8))
            ax.plot(x, bh, color=CYAN, lw=3.2, label="Buy and hold VOO")
            ax.set_yscale("log")
            ax.set_xlim(0, len(x) - 1)
            ax.set_ylim(0.3, max(12, float(bh.max()) * 1.2))
            ax.set_xticks(tick)
            ax.set_xticklabels([str(years[j]) for j in tick])
            ax.set_ylabel("Growth of $1 (log scale)")
            ax.set_title(title, loc="left", fontfamily="Inter Bold", fontweight=700, fontsize=22)
            ax.legend(frameon=False, loc="upper left", fontsize=13)
            note = (f"grey: all {n:,} random traders   amber: top 1% ({len(top)} traders)\n"
                    f"Traders beating VOO: {db['n_beat_voo']} of {n:,}") if show_all else (
                    f"The {len(top)} best of {n:,} random traders.  Avg win rate {_pct(db['top1pct_mean_win_rate'])}."
                    f"  Avg gain {_pct(db['top1pct_mean_total'])}.")
            ax.text(0.99, 0.04, note, transform=ax.transAxes, ha="right", fontsize=12, color=GREY)
            save(fig, name)

        spaghetti(True, "fig3_spaghetti_10000.png", f"{n:,} traders. Zero skill. Same rules.")
        spaghetti(False, "fig4_survivors_only.png", "What the Discord shows you")

        # 5. Distribution of final results
        fig, ax = plt.subplots(figsize=(13, 7.3))
        tot = (fin - 1) * 100
        edges = np.linspace(tot.min(), tot.max(), 81)
        ax.hist(tot, bins=edges, color=GREY, alpha=0.9)
        ax.hist(tot[top], bins=edges, color=AMBER)
        ax.axvline(b["total_return"] * 100, color=CYAN, lw=3)
        ax.set_ylabel("Number of traders")
        ax.set_xlabel(f"Total return over {y0}-{y1} (%)")
        ax.text(b["total_return"] * 100 - 8, ax.get_ylim()[1] * 0.85, "Buy and hold VOO", color=CYAN, ha="right",
                fontfamily="Inter Bold", fontweight=700)
        ax.set_title(f"Traders who beat VOO after costs: {db['n_beat_voo']} of {n:,}", loc="left",
                     fontfamily="Inter Bold", fontweight=700, fontsize=22)
        save(fig, "fig5_final_distribution.png")

        # 6. Winning-month streaks, and whether the top 1% kept winning
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 7), gridspec_kw={"width_ratios": [1.3, 1]})
        bins = np.arange(0, streak.max() + 2) - 0.5
        a1.hist(streak, bins=bins, color=GREY, rwidth=0.85)
        a1.hist(streak[streak >= 12], bins=bins, color=AMBER, rwidth=0.85)
        a1.set_xlabel("Longest run of winning months in a row")
        a1.set_ylabel("Number of traders")
        a1.set_title(f"{db['n_streak_ge12']:,} random traders won 12+ months in a row", loc="left",
                     fontfamily="Inter Bold", fontweight=700, fontsize=17)
        p = R["persistence"]
        vals = [p["top1_first_half_mean"] * 100, p["top1_second_half_mean"] * 100, p["all_second_half_mean"] * 100]
        a2.bar([0, 1, 2], vals, color=[AMBER, GREY, GREY], width=0.6)
        a2.set_xticks([0, 1, 2])
        a2.set_xticklabels(["Top 1%\nfirst half", "Same traders\nsecond half", "Everyone\nsecond half"], fontsize=12)
        for i, v in enumerate(vals):
            a2.text(i, v + 3, f"{v:.0f}%", ha="center", fontfamily="Inter Bold", fontweight=700)
        a2.set_title(f"Top 1% of {y0}-{split[2:]}, then {split}-{y1[2:]}", loc="left", fontfamily="Inter Bold", fontweight=700, fontsize=17)
        a2.set_ylabel("Average total return (%)")
        a2.grid(axis="x", visible=False)
        save(fig, "fig6_streaks_and_persistence.png")
    return paths
