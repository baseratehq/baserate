"""Episode 0's original simulation core, kept verbatim as the regression reference.

``prep`` and ``simulate`` below are copied unchanged from the Episode 0 script (ep00_sim.py, seed 20261213),
together with the constants they use. tests/test_framework_regression_ep00.py checks that the framework's
Episode 0 port reproduces them bit for bit on the same data. Do not edit these functions: if the framework
changes behaviour, the test must fail, not the reference move.
"""
import numpy as np, pandas as pd

SEED = 20261213
START = "2006-01-03"          # first trading day of the test (ATR warm-up uses Oct-Dec 2005)
N_TRADERS = 10_000
P_ENTRY = 0.20                # chance a flat trader buys at tomorrow's open (about one entry per 5 flat days)
ATR_LEN = 14
MAX_HOLD = 20                 # trading days, then sell at the close
COST_SIDE = 0.0002            # 2 bps per side (half-spread + slippage on SPY); $0 commission
HEADLINE = dict(k_target=0.5, ratio=5.0)   # target = 0.5 ATR, stop = 5x target = 2.5 ATR (chosen from the sweep to land near the "85%" pitch)
SWEEP_RATIOS = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0]
K_TARGET = 0.5

def prep(spy, irx):
    h, l, c, o = spy["High"], spy["Low"], spy["Close"], spy["Open"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / ATR_LEN, adjust=False, min_periods=ATR_LEN).mean().shift(1)  # known before the open
    cash = (irx.reindex(spy.index).ffill().shift(1) / 100 / 252).fillna(0.0)             # T-bill yield on flat days
    df = pd.DataFrame({"o": o, "h": h, "l": l, "c": c, "atr": atr, "cash": cash}).loc[START:]
    assert df["atr"].notna().all()
    return df

def simulate(df, n, k_target, ratio, rng, cost=COST_SIDE, p=P_ENTRY, max_hold=MAX_HOLD, keep_curves=False):
    o, h, l, c, atr, cash = (df[k].to_numpy(float) for k in ["o", "h", "l", "c", "atr", "cash"])
    T = len(df); idx = df.index
    kt, ks = k_target, k_target * ratio
    pos = np.zeros(n, bool); entry = np.zeros(n); stop = np.zeros(n); tgt = np.zeros(n)
    held = np.zeros(n, int); ceq = np.ones(n); eq = np.ones(n); pre = np.ones(n)
    peak = np.ones(n); mdd = np.zeros(n)
    wins = np.zeros(n, int); trades = np.zeros(n, int)
    trade_ret, trade_code, trade_trader = [], [], []
    month_end = np.r_[np.where(idx.month[1:] != idx.month[:-1])[0], T - 1]
    me_set = {int(t): j for j, t in enumerate(month_end)}
    mon = np.zeros((n, len(month_end)), np.float32)
    inmkt_days = 0
    step = 5; curve_days = sorted(set(list(range(0, T, step)) + [T - 1]))
    cur = np.zeros((n, len(curve_days)), np.float32) if keep_curves else None
    cd_map = {d: j for j, d in enumerate(curve_days)}
    for t in range(T):
        flat = ~pos
        enter = flat & (rng.random(n) < p)
        sit = flat & ~enter
        eq[sit] *= 1 + cash[t]
        if enter.any():
            pre[enter] = eq[enter]
            entry[enter] = o[t]; stop[enter] = o[t] - ks * atr[t]; tgt[enter] = o[t] + kt * atr[t]
            ceq[enter] = eq[enter] * (1 - cost); held[enter] = 0; pos[enter] = True
        inp = pos.copy()
        held[inp] += 1
        inmkt_days += inp.sum()
        # Exit logic, in this order: gap through stop -> gap through target -> intraday stop (stop wins ties) -> intraday target -> time stop
        gap_dn = inp & (o[t] <= stop)
        gap_up = inp & ~gap_dn & (o[t] >= tgt)
        hit_s = inp & ~gap_dn & ~gap_up & (l[t] <= stop)
        hit_t = inp & ~gap_dn & ~gap_up & ~hit_s & (h[t] >= tgt)
        time_x = inp & ~gap_dn & ~gap_up & ~hit_s & ~hit_t & (held >= max_hold)
        ex = np.full(n, np.nan)
        ex[gap_dn | gap_up] = o[t]
        ex[hit_s] = stop[hit_s]; ex[hit_t] = tgt[hit_t]; ex[time_x] = c[t]
        out = gap_dn | gap_up | hit_s | hit_t | time_x
        stay = inp & ~out
        eq[stay] = ceq[stay] * c[t] / entry[stay]
        if out.any():
            ceq[out] = ceq[out] * ex[out] / entry[out] * (1 - cost)
            eq[out] = ceq[out]
            r = eq[out] / pre[out] - 1
            trade_ret.append(r.astype(np.float32))
            trade_code.append(np.where(hit_t[out] | gap_up[out], 1, np.where(time_x[out], 2, 0)).astype(np.int8))  # 1 target, 0 stop, 2 time
            trade_trader.append(np.nonzero(out)[0].astype(np.int32))
            trades[out] += 1; wins[out] += (r > 0)
            pos[out] = False
        peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq / peak - 1)
        if t in me_set: mon[:, me_set[t]] = eq
        if keep_curves and t in cd_map: cur[:, cd_map[t]] = eq
    # open trades at the end are marked to market in eq
    tr = np.concatenate(trade_ret); tc = np.concatenate(trade_code); tt = np.concatenate(trade_trader)
    return dict(final=eq, mdd=mdd, wins=wins, trades=trades, tr=tr, tc=tc, tt=tt, mon=mon,
                curves=cur, curve_days=np.array(curve_days), month_end=month_end,
                pct_in_market=inmkt_days / (n * T))

