"""Draw the chart on the front page: where Episode 0's 10,000 random traders ended up, against buy and hold.

    python scripts/readme_chart.py            # writes .github/images/random_traders.png
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "episodes" / "ep00_random_traders")]

import ep00  # noqa: E402
from baserate.brand import brand as b  # noqa: E402


def main(out=ROOT / ".github" / "images" / "random_traders.png"):
    md = ep00.market()
    total = (ep00.simulate(md, ep00.N_TRADERS, ep00.HEADLINE["ratio"]).final - 1) * 100
    hold = float(md.c[-1] / md.o[0] - 1) * 100
    n, ahead = len(total), int((total > hold).sum())
    y0, y1 = md.index[0].year, md.index[-1].year
    print(f"{n:,} traders, median {np.median(total):+.0f}%, best {total.max():+.0f}%, holding {hold:+.0f}%, ahead {ahead}")

    fig, ax = b.plt.subplots(figsize=(16, 7), dpi=100)
    fig.patch.set_facecolor(b.BG)
    ax.set_facecolor(b.BG)
    fig.subplots_adjust(left=0.035, right=0.965, top=0.74, bottom=0.17)
    ax.hist(total, bins=np.linspace(-75, 725, 81), color=b.CHANCE, rwidth=0.86)
    top = ax.get_ylim()[1]
    ax.axvline(hold, color=b.VOO, lw=5)
    ax.text(hold - 11, top * 0.93, f"Buy and hold  {hold:+.0f}%", color=b.VOO, ha="right", va="top", fontproperties=b.fp("bold", 27))
    ax.text(hold - 11, top * 0.81, f"Traders who beat it: {ahead}", color=b.TEXT, ha="right", va="top", fontproperties=b.fp("regular", 25))
    ax.annotate(f"Best random trader  {total.max():+.0f}%", (total.max(), top * 0.012), (total.max() - 12, top * 0.3), color=b.CLAIM,
                ha="right", fontproperties=b.fp("semibold", 23), arrowprops=dict(arrowstyle="-", color=b.CLAIM, lw=1.6))
    ax.set_xlim(-80, 745)
    ax.set_yticks([])
    ax.set_xticks(range(0, 701, 100), [f"{x:+d}%" if x else "0%" for x in range(0, 701, 100)], fontproperties=b.fp("regular", 22), color=b.MUTED)
    ax.tick_params(length=0, pad=10)
    ax.grid(False)
    for side in ("left", "right", "top"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(b.BORDER)
    fig.text(0.035, 0.885, f"{n:,} traders. Zero skill. {'None' if ahead == 0 else ahead} beat doing nothing.", color=b.TEXT, fontproperties=b.fp("xbold", 44))
    fig.text(0.035, 0.81, "Each bar counts traders who bought SPY on a dice roll, by total return.", color=b.MUTED, fontproperties=b.fp("regular", 25))
    fig.text(0.035, 0.035, f"SPY with dividends, {y0} to {y1}, after costs. Episode 0. Education only.", color=b.MUTED, fontproperties=b.fp("regular", 20))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, facecolor=b.BG)


if __name__ == "__main__":
    main(*sys.argv[1:])
