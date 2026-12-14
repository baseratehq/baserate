# Episode 0 — The 85% win rate, and 10,000 random traders

**Claim under test:** *"My system wins 85% of its trades."*

## The steelman

A high win rate is not a lie, and it is not nothing. A system that wins 85% of the time is easier to follow
than one that wins 40%: fewer losing streaks, fewer moments to abandon it. Win rate is also the one number a
trader can verify from their own statement without any statistics. If someone shows you a real 85% win rate on
hundreds of trades, they have shown you something true.

What the claim leaves out is **the base rate**: how often would *any* entry win, given the same exits? This
episode measures that.

## Method

Every rule was fixed before the results were seen, except one (the stop distance, flagged below).

| | |
|---|---|
| Instrument | SPY, daily, Yahoo, split- and dividend-adjusted. SPY stands in for VOO, which only starts in September 2010. |
| Window | 2006-01-03 to 2026-12-11, fixed in `ep00.py` so newer data can't move the numbers — 5,269 trading days, 20.9 years |
| Traders | 10,000, each long-only with one position at a time. On every flat day a trader buys the **next open** with probability 20%. No signal at all: a dice roll. |
| Exits | target 0.5 × ATR(14) above entry; stop *ratio* × target below; sell at the close of day 20 if neither hits. ATR uses data through the prior close only. |
| Fills | gap through the stop fills at the open (worse than the stop); gap through the target fills at the open; if one bar touches both, the **stop** is assumed to hit first; entry-day highs and lows count |
| Costs | 2 bps per side, no commission. Flat days earn the 13-week T-bill yield (Yahoo `^IRX`). No taxes. |
| Seed | 20261213 |

**The disclosed choice.** The headline ratio, 5:1 (stop 2.5 ATR, target 0.5 ATR), was picked *from the sweep*
because it lands near an "85% win rate" pitch. That is the demonstration: the win rate is a dial. Every ratio
is reported below, not just the headline one.

## Results

### Win rate is set by the exits, not the entries

10,000 random traders per row. "Breakeven" is the win rate at which the average win and average loss cancel.

| stop : target | trades | win rate | breakeven win rate | expectancy / trade | median trader, total | beat SPY |
|---|---:|---:|---:|---:|---:|---:|
| 1:1 | 9,628,014 | 48.2% | 52.5% | −6.2 bp | −30.9% | 0.00% |
| 2:1 | 8,812,354 | 67.6% | 67.5% | +0.2 bp | +22.4% | 0.00% |
| 3:1 | 8,189,264 | 76.6% | 75.7% | +2.5 bp | +41.2% | 0.00% |
| 4:1 | 7,708,170 | 81.9% | 80.4% | +5.0 bp | +63.8% | 0.00% |
| **5:1** | **7,301,417** | **85.6%** | **83.4%** | **+9.0 bp** | **+107.9%** | **0.00%** |
| 6:1 | 7,006,453 | 88.0% | 85.7% | +11.0 bp | +124.6% | 0.04% |
| 8:1 | 6,572,576 | 90.6% | 88.0% | +14.8 bp | +168.8% | 0.12% |

SPY buy-and-hold over the same window: **+722.5%** (10.6% a year, max drawdown −55.2%).

At 5:1, the average win is +0.68% and the average loss −3.45%: the 85.6% win rate is mostly the price of a
loss five times the size of a win.

### The three tests, on the headline rules

The framework's verdict on one dice-roll trader (seed 20261214) with the 5:1 exits, against 10,000 twins.
Twins enter at 19.5% per flat day, calibrated so their trade counts centre on the strategy's (722 entries;
twins 686–747, 5th–95th percentile).

| | strategy | twins (median) | SPY |
|---|---:|---:|---:|
| total return, after costs | +209.8% | +107.1% | +722.5% |
| CAGR | 5.5% | | 10.6% |
| max drawdown | −35.1% | | −55.2% |
| trades | 721 (t = 2.46) | 716 | |
| win rate | 86.3% | 85.6% (pooled) | |

| stamp | result | the number |
|---|---|---|
| Beats chance | **FAIL** | 87.6th percentile of its twins (needs 95th); p = 0.124 |
| Beats VOO | **FAIL** | 0 of 5 checks: full window +210% vs +722%; first half +50% vs +106%; second half +107% vs +299%; costs doubled +132%; one bar late +123% |
| Beats the real-world odds | **FAIL** | 87.6th percentile (needs 97th) |

Run it: `python -m baserate.framework run ep00 verdict --charts` (about 10 seconds; charts land in `out/ep00/`).

## Findings

1. **An 85% win rate is available to anyone, with no skill**, by placing the stop five times further away than
   the target. The 10,000 traders here had no signal at all and won 85.6% of 7.3 million trades.
2. **The win rate moves with the stop, and the breakeven moves with it.** At every ratio the win rate sits within
   a few points of its own breakeven (0.1 to 4.3 points). Moving the stop out buys win rate and pays for it in loss size.
3. **None of the 10,000 beat buy-and-hold at the headline ratio.** A long-only trader in the market 45% of the
   time gives up the other 55% of a rising market.
4. **A t-stat above 2 on a random trader.** The trader the stamps were run on has a per-trade t-stat of 2.46,
   "significant" by the usual test. It has no edge: it is a dice roll, and it sits at the 87.6th percentile of
   its twins. The usual t-test asks whether the average trade beats zero; in a market that drifts up, almost
   any long entry does. The twins ask the right question: does it beat *the same rules with random entries*?

## Results that cut against the episode

- **The win rate isn't fake money.** The median random trader at 5:1 made +107.9% over 20.9 years, and 97.7%
  of them finished profitable. Positive expectancy at these ratios is real — it comes from being long a rising
  market, which buy-and-hold does better.
- **At 6:1 and 8:1, a few random traders did beat SPY** (4 and 12 of 10,000). "Zero of 10,000" holds at the
  headline ratio only.
- **Costs matter more than the entries.** At 0 bps the median 5:1 trader makes +175.6% and 6 of 2,000 beat SPY;
  at 5 bps the median falls to +33.3%.

## Limitations

- **One market history.** 2006–2026 was mostly a rising market. The 10,000 traders share it, so they are not
  10,000 independent samples of "the world"; the result could differ in a long bear market.
- **Daily bars.** When one bar touches both stop and target, the stop is assumed to hit first. That is
  pessimistic for the traders; the true intraday order is unknown.
- **Costs are an assumption.** 2 bps per side is roughly right for SPY at retail size; the sweep above shows how
  much depends on it.
- **Yahoo revises adjusted history** for dividends. Re-downloading later can move decimals (not counts).
- **The 5:1 ratio was chosen from the sweep.** That is disclosed and is the demonstration, but it means the
  headline row is a selected one.

## What would change the verdict

- A real strategy whose entries put it above the 95th percentile of its twins, with the same exits, would pass
  "beats chance" — this episode's random trader cannot, by construction, except by luck about 5% of the time
  (the test suite checks that rate).
- Finding 3 would weaken in a market that fell or went sideways for years: being out of the market 55% of the
  time would then help, not hurt.
- If one-bar intraday order were known (from minute data), the stop-first assumption could be replaced, which
  would raise win rates slightly at every ratio.

## Reproducing

**In your browser, nothing to install:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep00_random_traders/ep00_random_traders.ipynb) runs [`ep00_random_traders.ipynb`](ep00_random_traders.ipynb) on Colab's free tier: the same code, a settings cell to change the seed, stop or costs, and a table that checks your run against the numbers below.

**On your machine:**

```bash
python scripts/fetch_data.py                                      # once
python -m baserate.framework run ep00 reproduce --charts          # every number and the six figures in the video (~1 min)
python -m baserate.framework run ep00 verdict --charts            # the three stamps + four verdict charts (~10 s)
python -m pytest tests/test_framework_regression_ep00.py -q       # framework vs the original code, bit for bit
```

The test window is fixed at 2006-01-03 to 2026-12-11, the episode's last trading day, so newer data in your download can't move the numbers. Output lands in `out/ep00/`. `ep00_charts.py` draws the six figures shown in the video as static charts. The video's animated versions were drawn from the original simulation's output, which this code reproduces bit for bit, so every number on screen is one the code makes.

**Change the dice, or the stop.** The video's numbers come from one seed and a 5:1 stop:target ratio. Try others:

```bash
python -m baserate.framework run ep00 reproduce --seed 7 --charts             # different dice rolls
python -m baserate.framework run ep00 reproduce --ratio 3 --charts            # stop 3x the target, not 5x
python -m baserate.framework run ep00 verdict --seed 7 --ratio 3 --charts     # the stamps for those rules
```

The numbers will move: that's what a new seed is for. The question is whether the conclusion moves with them.
Seed 7 at 3:1, for example, gives a typical trader a 77% win rate and +42% over twenty years, against +722% for
buy and hold, and 0 of 10,000 random traders beat it. The figures' titles and the footer's seed are computed from
the run, so they stay honest whatever you change.

**Try enough seeds and a dice-roller will "beat chance."** `verdict --seed 7 --ratio 3` is one: that trader's
entries are pure coin flips, yet its +153% lands at the 96.1st percentile of its 10,000 twins (t = 2.07), so the
first stamp says PASS. That is the test working as designed, not a flaw: a 95th-percentile bar lets about 1 random
strategy in 20 through, and the framework's own tests check that it does (`test_framework_stats.py`). The other two
stamps still fail (it trails buy and hold, +153% against +722%), which is why the verdict card needs all three, and
why one passing seed proves nothing. Anyone who shows you their best seed is showing you the survivors chart.

`reproduce` rebuilds Episode 0's original results through the framework's engine and matches the original
simulation exactly on the same data (`tests/reference/ep00_reference.py` holds that original, unchanged).
`--compare <results.json>` diffs a run against any earlier one.

*Education only. Not financial advice.*
