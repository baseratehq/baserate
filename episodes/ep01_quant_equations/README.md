# Episode 1: The seven quant equations

**Claim under test:** *"Seven public equations are the whole quant stack: Kelly, Kalman, Hawkes, Hurst,
Ornstein-Uhlenbeck, Shannon entropy and Benford. Backtest them on free data and you have what the hedge funds have."*

*Education only. Not financial advice.*

## The steelman

The post is right about more than it gets wrong. All seven are real mathematics, they are public, and most of
them are taught in quant finance courses for good reasons:

- **Kelly (1956)** really is the bet size that maximises long-run growth when you know your edge.
- **Kalman (1960)** really is the best linear estimate of a hidden level from noisy observations.
- **Hawkes (1971)** really does describe events that cause more events, and market shocks do cluster.
- **Hurst** exponents really do separate trending, random and mean-reverting series in the lab.
- **Ornstein-Uhlenbeck** really is the standard model of something pulled back to a mean, and pairs desks use it.
- **Shannon (1948) entropy** really does measure how predictable a sequence is.
- **Benford (1938)** really is used by forensic accountants to flag invented numbers.

And the advice to backtest on free data before believing anyone is exactly this channel's advice. So we took it.

What the post leaves out is that **none of the seven is a trading rule.** An equation tells you how to estimate
something. A trading rule says when to buy and when to sell. The gap between them is where the edge has to come
from, and it is the part nobody posts.

## Method

Each equation testable on daily data got the most common textbook rule built around it. The rules, the
parameter grids, the markets and the windows were **frozen and recorded before any of them was run on market
data**. Every grid value is reported below, not the best one.

| | |
|---|---|
| Data | Yahoo daily bars, split- and dividend-adjusted (total return); FRED's 3-month T-bill (DGS3MO) as cash. Free, no key. |
| Windows | SPY and KO/PEP 1995-01-03; QQQ 2001-01-02; IWM 2002-01-02; TLT 2004-01-02; GLD 2006-01-03; GDX/GLD 2008-01-02. All end 2026-12-11, fixed in `ep01.py`. Each rule is computed on the full history from 1993 (or the ticker's first day), so every lookback is complete on day one. |
| Timing | The position on day *t* is decided from closes through *t − 1* and entered at *t*'s open. Every rule is checked by scrambling the future and confirming past positions don't move (`tests/test_ep01_quant_rules.py`). |
| Costs | 2 bps per side on every change of position. Days out of the market earn the T-bill rate. Shorts (pairs only) are assumed free to borrow. |
| Twins | 10,000 per setting, seed 20261213. A twin keeps the rule's own stretches in and out of the market, each with its exact length, and deals them out in random order (`baserate/framework/hold.py`). Same number of trades, same time in the market, same costs; only the timing is random. For pairs, each stretch's side (long A or short A) is also a coin toss. |
| Benchmark | VOO after fees; every window here starts before VOO existed (September 2010), so SPY stands in for it. |

### The rules

- **Kalman.** A local-level Kalman filter on log price, at five noise ratios q/r (0.001 to 0.1; default 0.01).
  Long while yesterday's close is above the filtered level, otherwise in cash. **The control:** the same rule
  with an exponential moving average whose span matches the filter's steady-state gain.
- **Hurst.** The corrected rescaled-range Hurst exponent (Anis-Lloyd 1976) of daily log returns over a trailing
  window of 64, 128 or 256 days. If H > 0.5 + band (0.03, 0.05, 0.10), follow the trend: long if the 20-day
  return is up. If H < 0.5 − band, fade it: long if the 5-day return is down. Otherwise cash.
- **Ornstein-Uhlenbeck pairs.** KO against PEP and GDX against GLD. Each day, the hedge ratio comes from a
  regression of log A on log B over 126 or 252 days; the spread's z-score and its OU half-life come from the same
  window. Enter at |z| > 1.5, 2 or 2.5 (half the equity long one leg, half short the other), only if the
  half-life is 1 to 60 days. Exit when z crosses zero, after three half-lives, or at |z| > 4.
- **Shannon entropy filter.** The entropy of three-day up/down patterns over the trailing 30, 60 or 120 days. In
  the market only while it is below its own trailing one-year 40th, 50th or 60th percentile (low entropy = more
  predictable). Applied to buy-and-hold, and to the Kalman rule.
- **Hawkes "calm" filter** (SPY only). A shock is a day of −2% or worse. A self-exciting Hawkes process is fitted
  by maximum likelihood to every shock up to each 31 December and used for the next year. Long SPY except while
  the shock intensity is above k = 1.5, 2 or 3 times its background rate.
- **Kelly** is a bet size, not a signal, so it is tested as sizing (below). **Benford** is a fraud-audit test
  with no possible trading rule, so it gets a demonstration, not stamps.

## Results

### The headline

| | settings tested | beat chance | luck alone would give | beat VOO | beat the real-world odds |
|---|---|---|---|---|---|
| SPY (single-asset rules, Hawkes, pairs) | 47 | 0 | 2.4 | 0 | 0 |
| QQQ, IWM, TLT, GLD (Kalman, Hurst, entropy on buy-and-hold) | 92 | 2 | 4.6 | 0 | 2 |
| **all frozen settings** | **139** | **2** | **7.0** | **0** | **2** |

The run also tried the entropy filter on Kalman on QQQ, IWM, TLT and GLD, which the frozen plan didn't include.
None of those 36 pass; with them, the count is 2 of 175 against 8.8 by luck. They are marked † below.

**Nothing beats VOO**, in any market, at any setting. Luck alone would let about seven settings past "beats
chance"; two got through. That is what rules with no timing skill look like. (The settings overlap, so the luck
count is a guide, not an exact probability.)

### Each default rule against its twins

*Chart: `out/ep01/fig2_rules_vs_their_twins.png`*

| market | rule (default setting) | trades | in market | total return | twins' median | percentile | buy-and-hold |
|---|---|---|---|---|---|---|---|
| SPY | Kalman, q/r 0.01 | 516 | 66% | +337% | +849% | 4 | +2,578% |
| SPY | Hurst, window 128, band 0.05 | 679 | 24% | +100% | +207% | 16 | +2,578% |
| SPY | Entropy on buy-and-hold, 60 days, 50th | 239 | 50% | +257% | +614% | 6 | +2,578% |
| SPY | Entropy on Kalman, 60 days, 50th | 372 | 36% | +211% | +364% | 19 | Kalman alone +337% |
| SPY | Hawkes calm filter, k 2 | 44 | 43% | +528% | +577% | 43 | +2,578% |
| KO/PEP | OU pairs, entry 2, 252 days | 71 | 41% | +38% | +45% | 43 | SPY +2,578% |
| GDX/GLD | OU pairs, entry 2, 252 days | 50 | 39% | +39% | +7% | 78 | SPY +577% |
| QQQ | Kalman, q/r 0.01 | 417 | 63% | +594% | +432% | 68 | QQQ +1,199%, SPY +746% |
| IWM | Kalman, q/r 0.01 | 439 | 61% | +46% | +248% | 6 | IWM +647%, SPY +858% |
| TLT | Kalman, q/r 0.01 | 404 | 53% | +9% | +53% | 15 | TLT +107%, SPY +856% |
| GLD | Kalman, q/r 0.01 | 346 | 56% | +174% | +194% | 43 | GLD +552%, SPY +722% |

"Percentile" is where the rule's after-cost total return lands among its 10,000 twins: 95 or more beats chance.
Every row's full record (both halves, costs doubled, one day late, the twins' distribution) is in
`ep01_run.json`.

### Every setting

*Corrected December 24, 2026: the QQQ figures in this README first came from a price file that stopped on July 28, 2026, not December 11.
Rerun on the full data, most QQQ numbers moved a little. No pass or fail changed.*

Percentile among 10,000 twins. **Bold** passes "beats chance". † = run beyond the frozen plan.

| setting | SPY | QQQ | IWM | TLT | GLD |
|---|---|---|---|---|---|
| Kalman, q/r 0.001 | 29 | 55 | 41 | 43 | 54 |
| Kalman, q/r 0.003 | 37 | 48 | 41 | 27 | 27 |
| Kalman, q/r 0.01 | 4 | 68 | 6 | 15 | 43 |
| Kalman, q/r 0.03 | 1 | 9 | 4 | 3 | 57 |
| Kalman, q/r 0.1 | 0 | 2 | 0 | 6 | 86 |
| Hurst, window 64, band 0.03 | 63 | 89 | 51 | 91 | 40 |
| Hurst, window 64, band 0.05 | 49 | 91 | 46 | **99** | 42 |
| Hurst, window 64, band 0.1 | 19 | 54 | 59 | 72 | 54 |
| Hurst, window 128, band 0.03 | 17 | 74 | 51 | 86 | 48 |
| Hurst, window 128, band 0.05 | 16 | 34 | 6 | **98** | 41 |
| Hurst, window 128, band 0.1 | 20 | 0 | 67 | 53 | 22 |
| Hurst, window 256, band 0.03 | 59 | 37 | 52 | 89 | 20 |
| Hurst, window 256, band 0.05 | 21 | 18 | 53 | 56 | 16 |
| Hurst, window 256, band 0.1 | 0 | 54 | 58 | 25 | 56 |
| Entropy on buy-and-hold, 30 days, 40th | 42 | 72 | 18 | 53 | 87 |
| Entropy on buy-and-hold, 30 days, 50th | 32 | 48 | 24 | 81 | 90 |
| Entropy on buy-and-hold, 30 days, 60th | 15 | 25 | 27 | 81 | 76 |
| Entropy on buy-and-hold, 60 days, 40th | 13 | 76 | 14 | 22 | 21 |
| Entropy on buy-and-hold, 60 days, 50th | 6 | 68 | 35 | 51 | 29 |
| Entropy on buy-and-hold, 60 days, 60th | 16 | 93 | 63 | 36 | 24 |
| Entropy on buy-and-hold, 120 days, 40th | 47 | 52 | 71 | 65 | 48 |
| Entropy on buy-and-hold, 120 days, 50th | 43 | 13 | 85 | 17 | 21 |
| Entropy on buy-and-hold, 120 days, 60th | 32 | 24 | 67 | 31 | 19 |
| Entropy on Kalman, 30 days, 40th | 3 | 54† | 2† | 51† | 69† |
| Entropy on Kalman, 30 days, 50th | 4 | 45† | 1† | 67† | 70† |
| Entropy on Kalman, 30 days, 60th | 3 | 67† | 1† | 76† | 64† |
| Entropy on Kalman, 60 days, 40th | 10 | 56† | 3† | 46† | 22† |
| Entropy on Kalman, 60 days, 50th | 19 | 48† | 5† | 62† | 39† |
| Entropy on Kalman, 60 days, 60th | 12 | 68† | 14† | 56† | 34† |
| Entropy on Kalman, 120 days, 40th | 13 | 50† | 15† | 79† | 33† |
| Entropy on Kalman, 120 days, 50th | 12 | 34† | 15† | 53† | 17† |
| Entropy on Kalman, 120 days, 60th | 15 | 44† | 14† | 84† | 21† |

| SPY / pairs setting | trades | in market | total return | twins' median | percentile |
|---|---|---|---|---|---|
| Hawkes calm filter, k 1.5 | 28 | 35% | +587% | +468% | 66 |
| Hawkes calm filter, k 2 | 44 | 43% | +528% | +577% | 43 |
| Hawkes calm filter, k 3 | 58 | 53% | +590% | +734% | 34 |
| Pairs KO/PEP, entry 1.5, 126 days | 167 | 56% | +104% | +20% | 94 |
| Pairs KO/PEP, entry 1.5, 252 days | 93 | 53% | +8% | +27% | 31 |
| Pairs KO/PEP, entry 2, 126 days | 134 | 40% | +90% | +42% | 83 |
| Pairs KO/PEP, entry 2, 252 days | 71 | 41% | +38% | +45% | 43 |
| Pairs KO/PEP, entry 2.5, 126 days | 97 | 27% | +99% | +63% | 78 |
| Pairs KO/PEP, entry 2.5, 252 days | 50 | 20% | +132% | +78% | 90 |
| Pairs GDX/GLD, entry 1.5, 126 days | 114 | 55% | −20% | −4% | 33 |
| Pairs GDX/GLD, entry 1.5, 252 days | 70 | 55% | +2% | −2% | 54 |
| Pairs GDX/GLD, entry 2, 126 days | 88 | 42% | −0% | +3% | 46 |
| Pairs GDX/GLD, entry 2, 252 days | 50 | 39% | +39% | +7% | 78 |
| Pairs GDX/GLD, entry 2.5, 126 days | 55 | 23% | +30% | +16% | 67 |
| Pairs GDX/GLD, entry 2.5, 252 days | 40 | 25% | +37% | +15% | 74 |

*Chart: `out/ep01/fig3_every_setting.png`*

### Kelly

Kelly is sizing, so it was tested three ways.

**1. A claimed win rate, traded at the real one.** Kelly says: at even money, bet 2p − 1 of the account. Someone
who believes a "94% win rate" bets 88% a trade; a "70%" believer bets 40%. Episode 0's 10,000 random traders
won 48.2% of their trades at 1:1 on SPY. At that real win rate, the 88% bettor loses half the account in under
one trade on average and 99% of it in about 6. The 40% bettor loses half in about 7 trades and 99% in 45.

*Chart: `out/ep01/fig5_kelly_cold_open.png`*

**2. A real, known edge.** A 55% coin at even money, 1,000 bets, 10,000 simulated accounts:

| bet size | fraction of the account | accounts that ever fall to half | theory | median ending account |
|---|---|---|---|---|
| full Kelly | 10% | 46.9% | 50% | 150x |
| half Kelly | 5% | 11.1% | 12.5% | 43x |
| quarter Kelly | 2.5% | 0.67% | 0.78% | 9x |

"Theory" is the standard approximation for the chance of ever falling to a fraction *x* of the start at λ times
Kelly, *x*^(2/λ − 1), over an unlimited number of bets. With a known edge, full Kelly makes the most money and
still halves the account about half the time. That is why practitioners who use Kelly commonly bet a fraction of it.

*Chart: `out/ep01/fig6_kelly_known_edge.png`*

**3. Kelly sizing of the rules.** Each default SPY rule was sized by Kelly estimated only from its own past
stretches in the market (at least 20 completed, size capped at 2x):

| rule | unsized | full Kelly | half Kelly | quarter Kelly |
|---|---|---|---|---|
| Kalman | +337%, worst drawdown −40% | +393%, −66% | +335%, −40% | +250%, −21% |
| Hurst | +100%, −43% | +42%, −47% | +98%, −21% | +126%, −7% |
| Entropy on buy-and-hold | +257%, −52% | +40%, −79% | +160%, −40% | +208%, −21% |
| Hawkes calm filter | +528%, −16% | +691%, −23% | +452%, −16% | +351%, −16% |

Kelly multiplies whatever edge you *estimate*. When the estimate is noise, full Kelly turns noise into deeper
drawdowns: it wrecked the entropy filter. No stamps here: this is an illustration, and borrowed money pays only
the T-bill rate, which flatters leverage.

### Benford

SPY's daily share volume, 8,040 days from 1995: the first digit is 1 on 27.1% of days, against Benford's 30.1%.
The mean absolute deviation is 0.029, "nonconformity" by Nigrini's first-digit bands (close conformity below
0.006). So the first claim fails on its own terms. And a perfect fit would still say nothing about where the
price goes next: Benford's law is about how numbers are spread across orders of magnitude, not about tomorrow.

*Chart: `out/ep01/fig7_benford.png`*

## Findings

1. **The Kalman filter rule is a moving average.** On all five settings, the Kalman rule and an EMA with the
   matching span hold the same position on every one of the 8,040 days: same trades, same return. The filter settles into its steady state within 15 to 160 days (depending on q/r), long before the
   window opens, and its steady state *is* an EMA. The math is more impressive; the
   trading rule is the oldest one there is.

   *Chart: `out/ep01/fig1_kalman_is_an_ema.png`*

2. **On SPY, these rules time the market worse than chance.** 32 of the 35 single-asset SPY settings land below
   their twins' median, and the faster Kalman settings sit at the 0th and 1st percentile. A diagnostic (not one of
   the frozen tests): the default Kalman rule turned upside down, long only when the close is *below* the filter,
   lands at the 96th percentile of its twins. SPY's daily moves since 1995 have tended to reverse rather than
   continue at this horizon, so a trend rule keeps selling the dips that bounce.
3. **The two passes look like luck.** Both are the Hurst rule on TLT at band 0.05, windows 64 and 128 (99th
   and 98th percentiles). Their neighbours on the grid fail (band 0.03: 91st and 86th; band 0.10: 72nd and 53rd;
   window 256: 56th), the same settings don't pass on the other four markets, and both fall apart in the second
   half of the window (+34% and +10% from mid-2015, against SPY's +302%). Two passes from 139 tries is fewer than
   luck would hand out.
4. **Pairs trading on daily closes earns small, unreliable returns.** No pair setting beats chance. KO/PEP at
   entry 1.5 over 126 days comes closest (94th percentile, +104% over 32 years); its neighbour at 252 days makes +8%.
5. **The entropy filter removes return without improving timing.** On SPY it turns buy-and-hold's +2,578% into
   +257% at the default and lands below the twins' median on every setting.
6. **Kelly does what the math says, which is exactly the danger.** It maximises growth for an edge you know.
   On an edge you've only estimated, or one claimed by someone else, it maximises the damage.

## Results that cut against the episode

- **The Hawkes filter does something real, just not what makes money.** Its return fails "beats chance" (43rd
  percentile), but its worst drawdown is −16%, against −55% for buy-and-hold and −42% for the median twin. Only 4
  of 10,000 twins, with the same time in the market and random timing, fell less. At k = 1.5 and 3 the share is
  0.3% and 0.2%. Shocks do cluster, and stepping aside after a cluster avoids the worst of a crash. The cost: out
  of the market 57% of the time, it also misses the rebounds, and makes +528% against buy-and-hold's +2,578%.
  **This was found after the run.** Drawdown was not one of the frozen tests, so it is an observation to test on
  other markets and periods, not a result this episode has proven.

  *Chart: `out/ep01/fig4_hawkes_drawdowns.png`*

- **QQQ's Kalman rule beat its twins' median** (68th percentile, +594%) and beat SPY in the first half (+121% against +75%). It still
  trailed holding QQQ itself (+1,199%) and SPY over the whole window (+746%).
- **The inverted Kalman rule (96th percentile) would pass "beats chance".** It wasn't in the frozen plan, it was
  found by looking at the results, and it is one setting on one market, so it is reported as a diagnostic.
  Testing it properly means freezing it now and running it on data it hasn't seen.

## Limitations

- **One market history per instrument.** 1995-2026 was mostly a rising market for US stocks. Twins share it.
- **Daily data only.** Several of these equations are used by professionals on intraday or tick data (Hawkes
  especially), at speeds and costs no retail trader has. This episode tests what a viewer can do with free daily
  data, not what a market-making desk does.
- **One textbook rule per equation.** A cleverer rule might do better. But every choice we made was fixed before
  the run and swept, and a rule tuned after seeing results would need fresh data to mean anything.
- **Costs are an assumption.** 2 bps per side is about right for these ETFs at retail size, generous for KO, PEP
  and GDX, and ignores borrow fees on the short legs. Every pass is also re-checked at 4 bps.
- **Yahoo revises adjusted history** for dividends. A new download can move decimals.
- **The twins keep each rule's exact stretches.** That is the strictest fair comparison (same trades, same time in
  the market), but it means a rule that is good at *how long* to stay in, not *when*, gets no credit.

## What would change the verdict

- A rule that passes "beats chance" on its default **and its neighbours**, on more than one market, with the
  second half as good as the first.
- The inverted Kalman rule or the Hawkes drawdown effect holding up on markets and years this episode didn't use
  (international indexes, pre-1995 data), tested with the rule frozen first.
- For pairs: intraday data and realistic borrow costs could move the result either way.

## Reproducing

**In your browser, nothing to install:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep01_quant_equations/ep01_quant_equations.ipynb) runs [`ep01_quant_equations.ipynb`](ep01_quant_equations.ipynb) on Colab's free tier: each equation's default rule against its twins, Kelly and Benford, and a table that checks your run against the numbers above.

**On your machine:**

```bash
python scripts/fetch_data.py                                 # once
python -m baserate.framework run ep01 run                    # every rule, setting and market (~15 min)
python -m baserate.framework run ep01 kelly                  # the Kelly segment (~1 min)
python -m baserate.framework run ep01 benford                # the Benford demo
python -m baserate.framework run ep01 charts                 # the seven figures, from the three JSON files
python -m pytest tests/test_ep01_quant_rules.py tests/test_quant.py tests/test_hold.py -q
```

Output lands in `out/ep01/`. `--twins 2000` runs faster with rougher percentiles; `--seed` changes the twins'
dice. The windows end on 2026-12-11, so newer data in your download can't move the numbers.

**Code:** the rules are in [`ep01_rules.py`](ep01_rules.py), the runner in [`ep01.py`](ep01.py), the equations
in [`baserate/quant/`](../../baserate/quant/) (each tested against closed-form answers or simulation in
`tests/test_quant.py`), and the engine and twins in [`baserate/framework/hold.py`](../../baserate/framework/hold.py).

*Education only. Not financial advice.*
