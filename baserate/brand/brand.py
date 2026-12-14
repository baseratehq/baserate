"""BaseRateHQ brand kit: palette, fonts, and chart/card helpers.

Everything draws through matplotlib so charts, verdict cards, thumbnails, banners and logos
share one look.  Run  python build_samples.py  and  python build_logos.py  to regenerate samples.

Pixel-coordinate canvases: canvas(W, H) returns (fig, ax) where ax maps 1 unit = 1 output pixel
at scale=1 with the origin at the TOP-LEFT (y grows downward).  Sizes passed to fp() are in px.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

HERE = Path(__file__).parent

# --------------------------------------------------------------------------- palette
BG      = "#0B1220"   # canvas (deep navy-black; continuous with the existing BR avatar)
PANEL   = "#121B2E"   # cards, chart panels
GRID    = "#1F2B42"   # gridlines, hairlines
BORDER  = "#2A3850"   # card borders
TEXT    = "#E8EDF5"   # primary text
MUTED   = "#8E9BB0"   # secondary text, axis labels
CLAIM   = "#FFC233"   # amber: the claim being tested (the ONLY warm accent besides FAIL)
CHANCE  = "#7C8AA3"   # cool grey: chance / random-entry twins
VOO     = "#4DB6FF"   # sky blue: VOO / buy-and-hold benchmark
PASS    = "#2BD9A0"   # teal-green
FAIL    = "#FF5C4D"   # vermilion-red
PALETTE = dict(BG=BG, PANEL=PANEL, GRID=GRID, BORDER=BORDER, TEXT=TEXT, MUTED=MUTED,
               CLAIM=CLAIM, CHANCE=CHANCE, VOO=VOO, PASS=PASS, FAIL=FAIL)

GITHUB_PLACEHOLDER = "github.com/baseratehq/baserate"
BRAND_NAME = "BaseRateHQ"

# --------------------------------------------------------------------------- fonts
_FONT_FILES = {
    "regular":   "Inter-Regular.ttf",
    "semibold":  "Inter-SemiBold.ttf",
    "bold":      "Inter-Bold.ttf",
    "xbold":     "Inter-ExtraBold.ttf",
    "black":     "Inter-Black.ttf",
    "mono":      "JetBrainsMono-Regular.ttf",
    "monobold":  "JetBrainsMono-Bold.ttf",
    "monoxbold": "JetBrainsMono-ExtraBold.ttf",
}
_PT_PER_PX = 0.72   # at dpi=100, 1 px = 0.72 pt

def _ensure_fonts() -> dict[str, Path]:
    fdir = HERE / "fonts"
    missing = [f for f in _FONT_FILES.values() if not (fdir / f).exists()]
    if missing:
        raise FileNotFoundError(f"brand fonts missing from {fdir.name}/: {', '.join(missing)}")
    files = {k: fdir / v for k, v in _FONT_FILES.items()}
    for p in files.values():
        font_manager.fontManager.addfont(str(p))
    return files

FONTS = _ensure_fonts()

def fp(kind: str = "regular", px: float = 24) -> FontProperties:
    """FontProperties for a brand font at a size in pixels (1920x1080 reference)."""
    return FontProperties(fname=str(FONTS[kind]), size=px * _PT_PER_PX)

def text_w(s: str, kind: str, px: float) -> float:
    """Rendered width of a string in px."""
    prop = fp(kind, px)
    return TextPath((0, 0), s, size=prop.get_size_in_points(), prop=prop).get_extents().width / _PT_PER_PX

def use_style() -> None:
    plt.style.use(str(HERE / "baserate.mplstyle"))

use_style()

# --------------------------------------------------------------------------- canvas helpers
def canvas(W: int, H: int, scale: float = 1.0, bg: str = BG):
    """Figure of W*scale x H*scale pixels with a full-bleed pixel-coordinate axes (origin top-left)."""
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100 * scale, facecolor=bg)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
    fig._W, fig._H = W, H
    return fig, ax

def sub_axes(fig, x, y, w, h, **kw):
    """Chart axes placed by pixel rectangle (top-left origin)."""
    W, H = fig._W, fig._H
    return fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H], **kw)

def save(fig, path, scale: float = 1.0):
    fig.savefig(path, dpi=100 * scale, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path

def T(ax, x, y, s, kind="regular", px=24, color=TEXT, ha="left", va="baseline", alpha=1.0, **kw):
    return ax.text(x, y, s, fontproperties=fp(kind, px), color=color, ha=ha, va=va, alpha=alpha, **kw)

def rrect(ax, x, y, w, h, r=14, fc=PANEL, ec=None, lw=0, alpha=1.0, z=1):
    p = FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r, boxstyle=f"round,pad={r}", fc=fc,
                       ec=ec or "none", lw=lw * _PT_PER_PX, alpha=alpha, zorder=z, mutation_aspect=1)
    ax.add_patch(p); return p

def example_chip(ax, x, y, ha="right"):
    """Mandatory label on anything drawn from synthetic data."""
    s = "EXAMPLE DATA"
    w = text_w(s, "monobold", 20) + 28
    x0 = x - w if ha == "right" else x
    rrect(ax, x0, y, w, 36, r=6, fc="none", ec=CLAIM, lw=2, z=20)
    T(ax, x0 + w / 2, y + 25.5, s, "monobold", 20, CLAIM, ha="center", zorder=21)

def logo_mark_glyph(ax, cx, cy, size, claim=CLAIM, base=TEXT):
    """Brand glyph (concept A 'tail'): bell curve on a baseline with the claim marked far out in the right tail."""
    xs = np.linspace(-3.0, 3.0, 800); ys = np.exp(-xs ** 2 / 2)
    base_y = cy + size * 0.34
    lw = size * 0.07 * _PT_PER_PX
    ax.plot(cx + xs / 3.0 * size * 0.5, base_y - ys * size * 0.80, color=base, lw=lw, solid_capstyle="round", zorder=5)
    ax.plot([cx - size * 0.5, cx + size * 0.5], [base_y, base_y], color=base, lw=lw, solid_capstyle="round", zorder=5)
    tx = cx + 2.05 / 3.0 * size * 0.5; ty = base_y - np.exp(-2.05 ** 2 / 2) * size * 0.80
    ax.plot([tx, tx], [base_y, ty - size * 0.30], color=claim, lw=lw * 1.15, solid_capstyle="round", zorder=6)
    ax.add_patch(Circle((tx, ty - size * 0.36), size * 0.062, fc=claim, ec="none", zorder=7))

def footer(ax, W, H, source, github=GITHUB_PLACEHOLDER, y=None, margin=96, extra=None):
    y = y or H - 40
    ax.plot([margin, W - margin], [y - 30, y - 30], color=GRID, lw=1.5 * _PT_PER_PX)
    T(ax, margin, y, source, "regular", 20, MUTED)
    T(ax, W - margin, y, "Code: " + github, "mono", 20, MUTED, ha="right")
    if extra:
        T(ax, W / 2, y, extra, "regular", 20, MUTED, ha="center")

# --------------------------------------------------------------------------- synthetic EXAMPLE data
def example_data(n_traders: int = 10_000, years: int = 10, seed: int = 24, claim_pct: float = 96.0,
                 fee_bps: float = 5.0, start: float = 10_000.0):
    """Synthetic market + random-entry twins + a 'claimed strategy' that happens to rank ~claim_pct.
    NOT real data. Returns dict(t, paths[n,T], claim[T], voo[T], pct, fees, trades)."""
    rng = np.random.default_rng(seed)
    T_ = 252 * years
    r_m = rng.standard_t(4, T_) * 0.0095 / np.sqrt(2) + 0.00045   # fat-tailed daily market return
    # random-entry twins: 2-state Markov chain, ~50% in market, each switch pays fee_bps
    stay = 0.985
    flips = rng.random((n_traders, T_)) > stay
    pos = (np.cumsum(flips, axis=1) + rng.integers(0, 2, (n_traders, 1))) % 2
    switch = np.diff(pos, axis=1, prepend=pos[:, :1]) != 0
    idio = rng.normal(0.0, 0.0045, (n_traders, T_))          # each twin trades its own random stock: zero-mean noise, no edge
    r = pos * (r_m[None, :] + idio) - switch * fee_bps / 1e4
    eq = start * np.cumprod(1 + r, axis=1)
    eq = np.concatenate([np.full((n_traders, 1), start), eq], axis=1)
    voo = start * np.concatenate([[1.0], np.cumprod(1 + r_m)])
    term = eq[:, -1]
    order = np.argsort(term)
    idx = order[int(len(order) * claim_pct / 100)]
    claim = eq[idx]
    pct = 100.0 * (term < claim[-1]).mean()
    trades = int(switch[idx].sum())
    fees = float(np.sum(switch[idx] * fee_bps / 1e4 * (eq[idx][:-1])))
    t = np.arange(T_ + 1) / 252.0
    return dict(t=t, paths=eq, claim=claim, voo=voo, pct=pct, fees=fees, trades=trades, start=start)

# --------------------------------------------------------------------------- chart primitives
def _fmt_money(v, _=None):
    if v >= 1e6: return f"${v/1e6:.0f}M"
    if v >= 1e3: return f"${v/1e3:.1f}k".replace(".0k", "k")
    return f"${v:g}"

def style_axes(ax, log=True, ylim=None, xlabel=None, show_y=True, tick_px=22, ylabel="Account value (log scale)"):
    ax.set_facecolor("none")
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(BORDER)
    ax.grid(axis="y", color=GRID, lw=1.2 * _PT_PER_PX)
    ax.grid(axis="x", visible=False)
    ax.tick_params(axis="both", length=0, colors=MUTED, pad=10)
    if log:
        ax.set_yscale("log")
        if ylim: ax.set_ylim(*ylim)
        lo, hi = ax.get_ylim()
        ticks = [v for m in (1, 2, 5) for v in [m * 10 ** k for k in range(2, 8)] if lo <= v <= hi]
        ax.yaxis.set_major_locator(FixedLocator(sorted(ticks)))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.yaxis.set_major_formatter(FuncFormatter(_fmt_money))
    for lab in ax.get_xticklabels() + ax.get_yticklabels():
        lab.set_fontproperties(fp("mono", tick_px))
    if not show_y:
        ax.set_yticklabels([]); ax.grid(False)
    if xlabel:
        ax.set_xlabel(xlabel, fontproperties=fp("regular", tick_px), color=MUTED, labelpad=12)

def draw_spaghetti(ax, d, n_draw=900, claim=True, voo=False, band=True, claim_lw=3.2, path_alpha=0.20,
                   week=5, seed=1, highlight_top=None):
    """Grey random-trader curves + optional claim (amber) and VOO (blue). Returns nothing."""
    t, paths = d["t"], d["paths"]
    rng = np.random.default_rng(seed)
    sel = rng.choice(paths.shape[0], size=min(n_draw, paths.shape[0]), replace=False)
    ti = np.arange(0, len(t), week)
    if ti[-1] != len(t) - 1: ti = np.append(ti, len(t) - 1)
    segs = [np.column_stack([t[ti], paths[i, ti]]) for i in sel]
    ax.add_collection(LineCollection(segs, colors=CHANCE, linewidths=0.9, alpha=path_alpha, zorder=2, rasterized=True))
    if band:
        lo, med, hi = np.percentile(paths[:, ti], [5, 50, 95], axis=0)
        ax.fill_between(t[ti], lo, hi, color=CHANCE, alpha=0.10, lw=0, zorder=1)
        ax.plot(t[ti], med, color="#B5C0D3", lw=2.0 * _PT_PER_PX, ls=(0, (5, 4)), zorder=3, alpha=0.9)
    if highlight_top:
        term = paths[:, -1]
        top = np.argsort(term)[-int(len(term) * highlight_top):]
        segs = [np.column_stack([t[ti], paths[i, ti]]) for i in top[::max(1, len(top) // 18)]]
        ax.add_collection(LineCollection(segs, colors=CLAIM, linewidths=1.6, alpha=0.7, zorder=4))
    if voo:
        ax.plot(t, d["voo"], color=VOO, lw=3.0 * _PT_PER_PX, zorder=5, solid_capstyle="round")
    if claim:
        for w, a in ((claim_lw * 3.2, 0.10), (claim_lw * 2.0, 0.16)):
            ax.plot(t, d["claim"], color=CLAIM, lw=w * _PT_PER_PX, alpha=a, zorder=6, solid_capstyle="round")
        ax.plot(t, d["claim"], color=CLAIM, lw=claim_lw * _PT_PER_PX, zorder=7, solid_capstyle="round")
    ax.set_xlim(t[0], t[-1])

def _xticks_years(ax, years):
    ax.set_xticks(range(0, int(years) + 1, 2))
    ax.set_xticklabels([f"Yr {i}" for i in range(0, int(years) + 1, 2)])

def _end_label(ax, fig, x_px, y_val, ax_obj, lines, color, kind="bold", px=24, sub=None):
    """Direct label at right edge, anchored at a data y-value of ax_obj."""
    yd = ax_obj.transData.transform((ax_obj.get_xlim()[1], y_val))[1]
    ypx = fig._H - yd / (fig.dpi / 100.0)
    T(fig.axes[0], x_px, ypx + 8, lines, kind, px, color)
    if sub: T(fig.axes[0], x_px, ypx + 8 + px * 1.15, sub, "regular", px * 0.78, MUTED)
    return ypx

def _frame(fig, ax, title, subtitle, source, example, github, W=1920, H=1080, margin=96, extra=None):
    T(ax, margin, 92, title, "xbold", 50, TEXT)
    T(ax, margin, 140, subtitle, "regular", 26, MUTED)
    if example: example_chip(ax, W - margin, 62)
    footer(ax, W, H, source, github, margin=margin, extra=extra)

def spaghetti_plot(d, path, title="10,000 random traders vs. the claim", subtitle=None, scale=1.0,
                   source="Source: synthetic simulation", example=True, github=GITHUB_PLACEHOLDER,
                   costs="Costs included: 0.05% per switch", voo=True, bench_label="VOO, after fees"):
    W, H = 1920, 1080
    fig, ax = canvas(W, H, scale)
    n = d["paths"].shape[0]
    subtitle = subtitle or f"{n:,} random-entry twins: same market, same exits, same costs. Grey = chance."
    _frame(fig, ax, title, subtitle, source, example, github, extra=costs)
    pa = sub_axes(fig, 96, 190, 1440, 760)
    draw_spaghetti(pa, d, voo=voo)
    lo = np.percentile(d["paths"], 0.3) * 0.92; hi = max(np.percentile(d["paths"], 99.8), d["voo"].max(), d["claim"].max()) * 1.12
    pa.set_ylim(lo, hi); style_axes(pa, ylim=(lo, hi), xlabel=None)
    _xticks_years(pa, d["t"][-1])
    for lab in pa.get_xticklabels() + pa.get_yticklabels(): lab.set_fontproperties(fp("mono", 22))
    fig.canvas.draw()
    xl = 1580
    ends = [("CLAIMED STRATEGY", d["claim"][-1], CLAIM, f"{_fmt_money(d['claim'][-1])} · {d['pct']:.0f}th pct"),
            (bench_label, d["voo"][-1], VOO, _fmt_money(d["voo"][-1])),
            ("CHANCE (median twin)", float(np.median(d["paths"][:, -1])), "#B5C0D3", _fmt_money(float(np.median(d["paths"][:, -1]))))]
    ypos = []
    for name, val, col, sub in ends:
        yd = pa.transData.transform((d["t"][-1], val))[1] / (fig.dpi / 100.0)
        ypos.append([fig._H - yd, name, col, sub])
    ypos.sort(key=lambda r: r[0])
    for i in range(1, len(ypos)):                      # de-overlap labels
        if ypos[i][0] - ypos[i - 1][0] < 62: ypos[i][0] = ypos[i - 1][0] + 62
    for yy, name, col, sub in ypos:
        T(ax, xl, yy - 2, name, "bold", 22, col)
        T(ax, xl, yy + 26, sub, "mono", 22, TEXT)
    return save(fig, path, scale)

def equity_vs_voo(d, path, title="Claimed strategy vs. VOO, after costs", subtitle=None, scale=1.0,
                  source="Source: synthetic simulation", example=True, github=GITHUB_PLACEHOLDER, fee_note=None,
                  bench_label="VOO (buy & hold)", gap_label="GAP VS VOO"):
    W, H = 1920, 1080
    fig, ax = canvas(W, H, scale)
    t, s, v = d["t"], d["claim"], d["voo"]
    yrs = t[-1]
    cagr = lambda x: (x[-1] / x[0]) ** (1 / yrs) - 1
    dd = lambda x: x / np.maximum.accumulate(x) - 1
    subtitle = subtitle or "Same account, same period. Both lines include costs. Log scale."
    fee_note = fee_note or f"Costs included: 0.05% per switch · {d['trades']} switches · ${d['fees']:,.0f} paid"
    _frame(fig, ax, title, subtitle, source, example, github, extra=None)
    pa = sub_axes(fig, 96, 190, 1280, 480)
    for w_, a_ in ((9, 0.10), (5.5, 0.16)):
        pa.plot(t, s, color=CLAIM, lw=w_ * _PT_PER_PX, alpha=a_, zorder=3)
    pa.plot(t, v, color=VOO, lw=3.2 * _PT_PER_PX, zorder=4)
    pa.plot(t, s, color=CLAIM, lw=3.2 * _PT_PER_PX, zorder=5)
    pa.fill_between(t, s, v, where=v > s, color=FAIL, alpha=0.10, lw=0, zorder=1)
    lo = min(s.min(), v.min()) * 0.9; hi = max(s.max(), v.max()) * 1.15
    pa.set_xlim(0, yrs); style_axes(pa, ylim=(lo, hi))
    pa.set_xticks(range(0, int(yrs) + 1, 2)); pa.set_xticklabels([])
    for lab in pa.get_yticklabels(): lab.set_fontproperties(fp("mono", 22))
    pb = sub_axes(fig, 96, 730, 1280, 150)
    pb.fill_between(t, dd(s) * 100, 0, color=CLAIM, alpha=0.16, lw=0)
    pb.plot(t, dd(s) * 100, color=CLAIM, lw=2.2 * _PT_PER_PX)
    pb.plot(t, dd(v) * 100, color=VOO, lw=2.2 * _PT_PER_PX)
    pb.set_xlim(0, yrs); style_axes(pb, log=False)
    pb.set_ylim(min(dd(s).min(), dd(v).min()) * 100 * 1.15, 0)
    pb.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f}%"))
    pb.yaxis.set_major_locator(plt.MaxNLocator(3))
    _xticks_years(pb, yrs)
    for lab in pb.get_xticklabels() + pb.get_yticklabels(): lab.set_fontproperties(fp("mono", 22))
    T(ax, 96, 712, "DRAWDOWN (peak to trough)", "monobold", 18, MUTED)
    # stat panel
    px0 = 1430
    rrect(ax, px0, 190, 394, 690, r=14, fc=PANEL, ec=BORDER, lw=2)
    def block(y, name, col, rows):
        ax.plot([px0 + 30, px0 + 30], [y - 22, y + 4 + 40 * len(rows) - 24], color=col, lw=5 * _PT_PER_PX, solid_capstyle="butt")
        T(ax, px0 + 48, y, name, "bold", 24, col)
        for i, (k, val) in enumerate(rows):
            T(ax, px0 + 48, y + 40 * (i + 1), k, "regular", 22, MUTED)
            T(ax, px0 + 364, y + 40 * (i + 1), val, "monobold", 24, TEXT, ha="right")
    block(250, "CLAIMED STRATEGY", CLAIM, [("CAGR", f"{cagr(s)*100:.1f}%"), ("Max drawdown", f"{dd(s).min()*100:.0f}%"),
                                          ("Final value", _fmt_money(s[-1]))])
    block(480, bench_label, VOO, [("CAGR", f"{cagr(v)*100:.1f}%"), ("Max drawdown", f"{dd(v).min()*100:.0f}%"),
                                        ("Final value", _fmt_money(v[-1]))])
    gap = s[-1] / v[-1] - 1
    T(ax, px0 + 30, 705, gap_label, "monobold", 20, MUTED)
    T(ax, px0 + 30, 772, f"{gap*100:+.0f}%", "monoxbold", 62, PASS if gap > 0 else FAIL)
    T(ax, px0 + 30, 812, "final value, after costs", "regular", 22, MUTED)
    T(ax, 96, 965, fee_note, "mono", 21, TEXT)
    return save(fig, path, scale)

# --------------------------------------------------------------------------- stamps and verdict card
def draw_icon(ax, cx, cy, r, kind, color, lw=10):
    """Pass check / fail cross inside a ring, drawn with lines (no font glyphs)."""
    ax.add_patch(Circle((cx, cy), r, fc="none", ec=color, lw=lw * 0.55 * _PT_PER_PX, zorder=6))
    k = r * 0.42
    if kind == "pass":
        ax.plot([cx - k, cx - k * 0.2, cx + k * 1.05], [cy + k * 0.05, cy + k * 0.8, cy - k * 0.75], color=color,
                lw=lw * _PT_PER_PX, solid_capstyle="round", solid_joinstyle="round", zorder=7)
    else:
        ax.plot([cx - k, cx + k], [cy - k, cy + k], color=color, lw=lw * _PT_PER_PX, solid_capstyle="round", zorder=7)
        ax.plot([cx - k, cx + k], [cy + k, cy - k], color=color, lw=lw * _PT_PER_PX, solid_capstyle="round", zorder=7)

def stamp(ax, cx, cy, word, color, px=150, angle=-7, fill_alpha=0.16, kind="xbold", icon=None, z=30):
    """Big bordered stamp, rotated about its centre. Angle is degrees counter-clockwise on screen."""
    tw = text_w(word, kind, px)
    pad_x, pad_y = px * 0.32, px * 0.22
    iw = px * 0.95 if icon else 0
    w = tw + 2 * pad_x + iw + (px * 0.15 if icon else 0)
    h = px * 0.74 + 2 * pad_y
    tr = Affine2D().rotate_deg_around(cx, cy, -angle) + ax.transData      # y axis is inverted
    for inset, lw in ((0, px * 0.055), (px * 0.1, px * 0.016)):
        p = FancyBboxPatch((cx - w / 2 + inset + px * 0.1, cy - h / 2 + inset + px * 0.1), w - 2 * inset - px * 0.2, h - 2 * inset - px * 0.2,
                           boxstyle=f"round,pad={px*0.1}", fc=color if inset == 0 else "none", alpha=1,
                           ec=color, lw=lw * _PT_PER_PX, zorder=z, transform=tr)
        if inset == 0: p.set_facecolor((*matplotlib.colors.to_rgb(BG), 0.0))
        ax.add_patch(p)
    ax.add_patch(FancyBboxPatch((cx - w / 2 + px * 0.2, cy - h / 2 + px * 0.2), w - px * 0.4, h - px * 0.4,
                                boxstyle=f"round,pad={px*0.0}", fc=BG, alpha=0.92, ec="none", zorder=z - 2, transform=tr))
    ax.add_patch(FancyBboxPatch((cx - w / 2 + px * 0.2, cy - h / 2 + px * 0.2), w - px * 0.4, h - px * 0.4,
                                boxstyle=f"round,pad={px*0.0}", fc=color, alpha=fill_alpha, ec="none", zorder=z - 1, transform=tr))
    tp = TextPath((0, 0), word, size=fp(kind, px).get_size_in_points(), prop=fp(kind, px))
    ext = tp.get_extents()
    sc = 1 / _PT_PER_PX
    x0 = cx - w / 2 + pad_x + px * 0.1 + iw + (px * 0.15 if icon else 0)
    glyph = Affine2D().scale(sc, -sc).translate(x0 - ext.x0 * sc, cy + (ext.height * sc) / 2 - ext.y0 * sc * 0 - (-ext.y0 * sc) * 0) + tr
    from matplotlib.patches import PathPatch
    ax.add_patch(PathPatch(tp, fc=color, ec="none", transform=Affine2D().scale(sc, -sc).translate(x0 - ext.x0 * sc, cy + ext.height * sc / 2 + ext.y0 * sc) + tr, zorder=z + 1))
    if icon:
        ix = cx - w / 2 + pad_x + px * 0.1 + iw / 2
        # draw the icon through the same rotation by plotting in a rotated copy of the transform
        _icon_rot(ax, ix, cy, px * 0.38, icon, color, tr, z + 1, px)
    return w, h

def _icon_rot(ax, cx, cy, r, kind, color, tr, z, px):
    lw = px * 0.075
    ax.add_patch(Circle((cx, cy), r, fc="none", ec=color, lw=px * 0.04 * _PT_PER_PX, transform=tr, zorder=z))
    k = r * 0.42
    if kind == "pass":
        xs, ys = [cx - k, cx - k * 0.2, cx + k * 1.05], [cy + k * 0.05, cy + k * 0.8, cy - k * 0.75]
        ax.plot(xs, ys, color=color, lw=lw * _PT_PER_PX, solid_capstyle="round", solid_joinstyle="round", transform=tr, zorder=z)
    else:
        for xs, ys in (([cx - k, cx + k], [cy - k, cy + k]), ([cx - k, cx + k], [cy + k, cy - k])):
            ax.plot(xs, ys, color=color, lw=lw * _PT_PER_PX, solid_capstyle="round", transform=tr, zorder=z)

def verdict_card(path, title, subtitle, results, conclusion, scale=1.0, example=True,
                 source="Source: synthetic simulation", github=GITHUB_PLACEHOLDER):
    """results: three dicts {q, ok(bool), stat, caption}.  1920x1080."""
    W, H = 1920, 1080
    fig, ax = canvas(W, H, scale)
    m = 96
    T(ax, m, 98, "VERDICT", "monobold", 26, CLAIM)
    T(ax, m, 170, title, "xbold", 56, TEXT)
    T(ax, m, 216, subtitle, "regular", 26, MUTED)
    if example: example_chip(ax, W - m, 60)
    gap = 40; cw = (W - 2 * m - 2 * gap) / 3; y0, ch = 268, 600
    labels = ["BEAT CHANCE?", "BEAT VOO (after fees)?", "BEAT THE REAL ODDS?"]
    for i, r in enumerate(results):
        x = m + i * (cw + gap); col = PASS if r["ok"] else FAIL
        rrect(ax, x, y0, cw, ch, r=18, fc=PANEL, ec=BORDER, lw=2)
        ax.add_patch(Rectangle((x + 18, y0), cw - 36, 8, fc=col, ec="none", zorder=3))
        T(ax, x + 36, y0 + 70, f"{i+1}", "monobold", 26, MUTED)
        T(ax, x + 76, y0 + 70, labels[i], "bold", 31, TEXT)
        draw_icon(ax, x + cw / 2, y0 + 236, 90, "pass" if r["ok"] else "fail", col, lw=15)
        T(ax, x + cw / 2, y0 + 420, "PASS" if r["ok"] else "FAIL", "black", 84, col, ha="center")
        ax.plot([x + 36, x + cw - 36], [y0 + 466, y0 + 466], color=GRID, lw=2 * _PT_PER_PX)
        T(ax, x + cw / 2, y0 + 524, r["stat"], "monoxbold", 40, TEXT, ha="center")
        T(ax, x + cw / 2, y0 + 564, r["caption"], "regular", 22, MUTED, ha="center")
    T(ax, m, 952, conclusion, "semibold", 34, TEXT)
    footer(ax, W, H, source, github, margin=m, extra=None)
    return save(fig, path, scale)

# --------------------------------------------------------------------------- vector text (outlined, so SVG needs no fonts)
from matplotlib.patches import PathPatch
def text_path(ax, x, y, s_, kind="bold", px=40, color=TEXT, ha="left", z=10, alpha=1.0):
    """Draw text as outlined paths at baseline (x, y) in pixel coords. Returns width in px."""
    prop = fp(kind, px)
    tp = TextPath((0, 0), s_, size=prop.get_size_in_points(), prop=prop)
    e = tp.get_extents(); sc = 1 / _PT_PER_PX
    w = e.width * sc
    x0 = {"left": x, "center": x - w / 2, "right": x - w}[ha] - e.x0 * sc
    ax.add_patch(PathPatch(tp, fc=color, ec="none", alpha=alpha, zorder=z, transform=Affine2D().scale(sc, -sc).translate(x0, y) + ax.transData))
    return w

def with_claim(d, pct):
    """Copy of example data whose 'claim' is the twin at a given terminal-value percentile."""
    order = np.argsort(d["paths"][:, -1]); i = order[int(len(order) * pct / 100)]
    e = dict(d); e["claim"] = d["paths"][i]; e["pct"] = pct
    return e

# --------------------------------------------------------------------------- thumbnails (1280x720)
def _mini_chart(fig, rect, d, kind):
    x, y, w, h = rect
    a = sub_axes(fig, x, y, w, h)
    a.set_facecolor("none")
    for sp in a.spines.values(): sp.set_visible(False)
    a.set_xticks([]); a.set_yticks([]); a.grid(False)
    if kind == "spaghetti":
        draw_spaghetti(a, d, n_draw=450, voo=False, band=False, claim=False, path_alpha=0.22, highlight_top=0.01)
        lo = np.percentile(d["paths"], 0.5) * 0.95; hi = np.percentile(d["paths"], 99.9) * 1.05
    else:
        draw_spaghetti(a, d, n_draw=250, voo=True, band=False, claim=True, path_alpha=0.12, claim_lw=5.0)
        for ln in a.lines[-1:]: ln.set_linewidth(6 * _PT_PER_PX)
        lo = np.percentile(d["paths"], 1) * 0.95; hi = max(d["voo"].max(), d["claim"].max()) * 1.08
    a.set_yscale("log"); a.set_ylim(lo, hi); a.set_xlim(d["t"][0], d["t"][-1])
    a.yaxis.set_major_locator(NullLocator()); a.yaxis.set_minor_locator(NullLocator())
    return a

def thumbnail(path, lines, d, chart="spaghetti", stamp_word="FAIL", stamp_color=FAIL, stamp_icon="fail",
              tag="BaseRateHQ", example=True, scale=1.0):
    """lines: [(text, color), ...] 3-5 words total, uppercase. Returns path."""
    W, H = 1280, 720
    fig, ax = canvas(W, H, scale)
    # chart panel (right), bleeds off the edge so it reads as a window onto data
    rrect(ax, 640, 44, 596, 632, r=26, fc=PANEL, ec=BORDER, lw=2, z=1)
    _mini_chart(fig, (668, 80, 560, 560), d, chart)
    # headline, auto-fit to the left column
    col_w = 560
    pxs = [col_w / text_w(t_, "black", 100) * 100 for t_, _ in lines]
    px_ = min(150, *pxs)
    lh = px_ * 1.02
    y0 = 360 - (len(lines) * lh) / 2 + px_ * 0.82
    for i, (t_, c_) in enumerate(lines):
        text_path(ax, 56, y0 + i * lh, t_, "black", px_, c_)
    text_path(ax, 56, 676, tag, "bold", 30, MUTED)
    top = fig.add_axes([0, 0, 1, 1], zorder=10)       # overlay above the chart axes
    top.set_xlim(0, W); top.set_ylim(H, 0); top.axis("off"); top.patch.set_alpha(0)
    if example: example_chip(top, 672, 64, ha="left")
    stamp(top, 1000, 560, stamp_word, stamp_color, px=118, angle=-8, icon=stamp_icon)
    return save(fig, path, scale)

# --------------------------------------------------------------------------- channel banner (2560x1440)
SAFE_W, SAFE_H = 1544, 423          # YouTube safe area scaled from 1235x338 @ 2048x1152
def channel_banner(path, guides=False, tagline="Every trading claim, tested against chance."):
    W, H = 2560, 1440
    fig, ax = canvas(W, H)
    rng = np.random.default_rng(11)
    n, steps = 260, 220
    xs = np.linspace(-80, W + 80, steps)
    walks = np.cumsum(rng.normal(0, 1, (n, steps)), axis=1) * 15
    walks -= walks[:, :1]
    ramp = np.linspace(0, 1, steps) ** 0.9
    walks = walks * (0.35 + ramp)                    # fan opens left to right
    cy = H / 2 + 40
    segs = [np.column_stack([xs, cy + w_ * 0.9 + 20 * ramp - 0]) for w_ in walks]
    ax.add_collection(LineCollection(segs, colors=CHANCE, linewidths=1.6, alpha=0.20, zorder=1))
    # one claim line, amber, that finishes high
    cl = np.cumsum(rng.normal(0.9, 1.2, steps)) * 22
    cl = cl - cl[0]; cl = cl / cl.max() * 520
    ax.plot(xs, cy + 260 - cl * 0.95, color=CLAIM, lw=2.5 * 1.0, alpha=0.18, zorder=2)
    for w_, a_ in ((18, 0.07), (10, 0.12)):
        ax.plot(xs, cy + 260 - cl * 0.95, color=CLAIM, lw=w_ * _PT_PER_PX, alpha=a_, zorder=2)
    ax.plot(xs, cy + 260 - cl * 0.95, color=CLAIM, lw=4.5 * _PT_PER_PX, alpha=0.85, zorder=3)
    # dark radial glow behind the safe area so text stays crisp
    gx, gy = np.meshgrid(np.linspace(-1, 1, 400), np.linspace(-1, 1, 200))
    g = np.clip(1 - (gx ** 2 / 0.55 ** 2 + gy ** 2 / 0.55 ** 2), 0, 1) ** 0.8
    rgba = np.zeros((200, 400, 4)); rgba[..., :3] = matplotlib.colors.to_rgb(BG); rgba[..., 3] = g * 0.93
    ax.imshow(rgba, extent=(W / 2 - 1250, W / 2 + 1250, H / 2 + 330, H / 2 - 330), zorder=4, aspect="auto")
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    # lockup inside the safe area (centre 1544x423)
    cx, cyy = W / 2, H / 2
    text_w_ = text_w("BaseRateHQ", "black", 150)
    mark = 150
    total = mark + 40 + text_w_ + 16
    x = cx - total / 2
    logo_mark_glyph(ax, x + mark / 2, cyy - 62, mark * 1.0)
    text_path(ax, x + mark + 40, cyy - 8, "BaseRate", "black", 150, TEXT)
    wbr = text_w("BaseRate", "black", 150) + 16
    text_path(ax, x + mark + 40 + wbr, cyy - 8, "HQ", "black", 150, CLAIM)
    text_path(ax, cx, cyy + 84, tagline, "semibold", 46, MUTED, ha="center")
    if guides:
        gc = "#FF2BD6"
        def box(w_, h_, label, dy=0):
            ax.add_patch(Rectangle((cx - w_ / 2, cyy - h_ / 2), w_, h_, fc="none", ec=gc, lw=3, ls=(0, (6, 4)), zorder=30))
            T(ax, cx - w_ / 2 + 12, cyy - h_ / 2 + 36 + dy, label, "monobold", 26, gc, zorder=31)
        box(SAFE_W, SAFE_H, f"SAFE AREA {SAFE_W}x{SAFE_H} (all phones/tablets/desktop)", 0)
        box(W, SAFE_H + 0.1, "", 0)
        T(ax, 24, cyy - SAFE_H / 2 - 14, f"DESKTOP WIDE: full 2560 x {SAFE_H} band", "monobold", 26, gc, zorder=31)
        ax.add_patch(Rectangle((1, 1), W - 2, H - 2, fc="none", ec=gc, lw=3, zorder=30))
        T(ax, 24, 50, "TV: whole 2560x1440 canvas", "monobold", 26, gc, zorder=31)
    return save(fig, path)
