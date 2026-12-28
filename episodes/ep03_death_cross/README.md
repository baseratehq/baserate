# Episode 3: the death cross

**Claim under test:** *"This always happens before a crash. Sell."*

*Education only. Not financial advice.*

## The short answer

**As a crash warning, the death cross did no better than picking an ordinary day.** Since 1928, 7 of 50 crosses were followed by a 20% fall
within 12 months (14%). For any day at all, it was 18%.

**Selling on it made less money than holding, with a smaller worst fall.** $10,000 in SPY from February 1993 became $270,100 by selling at every
cross and buying back at every golden cross, and $310,400 by doing nothing. The worst fall on the way was 34% instead of 55%.

## The steelman

- **Look back from the crashes and it seems to work.** Of the 12 falls of 20% or more, 11 had a death cross before the bottom.
- The worst bear markets are slow. A signal that gets out late can still miss most of a two-year fall, and in 2000 and 2007 it did.
- **It beat the easy alternative.** A steady mix with the same average share in stocks ended with less money and a deeper worst fall.

## Method

The rules, settings, markets and stamps were **written down and locked before the test was run**. Everything found afterwards is labelled below.

| | |
|---|---|
| Death cross | The first close where the S&P 500's 50-day average is below its 200-day average, after a close where it wasn't. The golden cross is the reverse. |
| Crash | A close at least 20% below the close on the day of the cross, within 252 trading days (12 months). Also run at 10% and 15%, and at 3 and 6 months. |
| Ordinary days | The same question asked of every day since the averages exist, from October 1928. |
| Days already down | The same question asked of days that were about as far below their 12-month high as the cross was (within 2.5 points). |
| Selling | Own SPY while the 50-day is at or above the 200-day, T-bills otherwise. The signal is known at the close and traded at the next open. |
| Steady mix | The same average share in SPY as the rule (76%), the rest in T-bills, set back to that share each month. |
| Data | Yahoo daily bars: the S&P 500 index from December 1927 for the signal, and split- and dividend-adjusted SPY and VOO for the money. FRED T-bill rates. Free, no key. |
| Window | Prices end 2026-12-24, fixed in `ep03.py`. All 50 crosses have a full 12 months after them. |
| Costs | 2 bps a side. Taxes are ignored, and 15 taxable sales would make selling look worse. |

### Chance

- **For the warning:** the 50 dates are slid along history together, keeping their spacing, 10,000 times. Beating chance means more crashes than
  95% of the slides.
- **For selling:** 10,000 random-timing twins. Each has the same stretches in and out of the market as the rule, shuffled into a random order, with the
  same costs.

### The three stamps

- **Beats chance:** at or above the 95th percentile of the twins.
- **Beats VOO:** more money than holding over the full window, in each half, with costs doubled, and with every trade a day late. SPY stands in
  for VOO before September 2010.
- **Beats the real-world odds:** at or above the 97th percentile.

## Results: is it a warning?

| fall of at least | within | after a cross | any day | days already down | percentile among 10,000 slides |
|---|---|---|---|---|---|
| 10% | 3 months | 18% | 15% | 20% | 65.8 |
| 15% | 3 months | 6% | 8% | 9% | 22.1 |
| 20% | 3 months | 4% | 5% | 5% | 29.7 |
| 10% | 6 months | 26% | 25% | 31% | 49.0 |
| 15% | 6 months | 14% | 15% | 19% | 29.4 |
| 20% | 6 months | 8% | 10% | 11% | 23.3 |
| 10% | 12 months | 44% | 37% | 44% | 82.1 |
| 15% | 12 months | 28% | 26% | 30% | 63.8 |
| **20%** | **12 months** | **14%** | **18%** | **21%** | **16.1** |

None of the nine reaches 95. The seven crosses followed by a 20% fall came in November 1929, May 1937, March 1940, May 1962, June 1969,
October 2000 and December 2007.

**Looking back from the falls instead:**

| when a bear market ends | falls of 20% or more | with a cross before the low | with a cross before the fall reached 20% |
|---|---|---|---|
| at a new high | 12 | 11 | 9 |
| after a 20% rise from the low | 27 | 17 | 14 |

Both views are right. By the time the cross arrives, part of the fall is usually over, about a third of it in the middle case, so a *further* 20% is
unusual. Sometimes the whole crash is over. In 1987 the crash was October 19 and the cross was November 5. In 2020 the low was March 23 and the
cross was March 30.

A year after a cross, the index was higher 68% of the time, up 5.4% on average. For any day it was 70% and 7.9%.

## Results: does selling work?

### SPY, February 1993 to December 24, 2026, from $10,000

| | ends with | a year | worst fall |
|---|---|---|---|
| Hold | **$310,400** | 10.7% | −55% |
| Sell at the death cross, buy back at the golden cross | **$270,100** | 10.2% | **−34%** |
| Steady mix, 76% SPY and the rest T-bills | $180,400 | 8.9% | −45% |

| stamp | result |
|---|---|
| Beats chance | **FAIL** (87.7th percentile; needs 95) |
| Beats VOO | **FAIL**. It won the first half (557% against 253%) and lost the second (311% against 779%). It also trails over the full window, with doubled costs and a day late. |
| Beats the real-world odds | **FAIL** (needs 97) |

### Other averages, same account

| fast / slow days | sales | ends with | worst fall | percentile |
|---|---|---|---|---|
| **50 / 200** | 15 | $270,100 | −34% | 87.7 |
| 20 / 100 | 49 | $129,100 | −29% | 35.1 |
| 50 / 150 | 26 | $162,200 | −34% | 49.9 |
| 50 / 250 | 15 | $276,600 | −34% | 89.1 |
| 100 / 200 | 14 | $241,000 | −34% | 83.6 |
| price / 200 | 115 | $162,600 | −21% | 53.2 |

None ends ahead of holding. None beats chance.

### Other markets, each on its own averages

| market | from | rule | hold | worst fall, rule / hold | percentile | beats VOO test, against holding the same fund |
|---|---|---|---|---|---|---|
| QQQ, Nasdaq 100 | Dec 1999 | $184,800 | $90,800 | −36% / −83% | **97.6** | FAIL: lost the second half |
| IWM, US small companies | Mar 2001 | $18,900 | $83,500 | −50% / −59% | 2.4 | FAIL |
| EFA, developed markets abroad | Jun 2002 | $28,200 | $51,800 | −35% / −61% | 31.3 | FAIL |
| EWJ, Japan | Dec 1996 | $44,800 | $27,100 | −28% / −59% | 87.1 | FAIL: lost the second half |

### Back to 1928

The index without dividends, traded at the next close. Leaving out dividends flatters selling, because a holder would have been paid them. So it is run
twice: cash earning T-bills, and cash earning nothing.

| cash earns | rule multiplies money by | holding by | worst fall, rule / hold | percentile | against holding |
|---|---|---|---|---|---|
| T-bills | 1,075 | 341 | −49% / −86% | **98.6** | lost the second half (since 1978) |
| nothing | 370 | 341 | −52% / −86% | **98.5** | lost the second half, and trails a day late |

## Found after the test

These weren't in the locked rules. They came from checking the results.

- **Four crosses only just missed the 12-month line** (February 1941, March 1969, April 1973, July 1981). Each was 20% lower 13 to 14 months later. So
  the window was stretched:

  | within | after a cross | any day | percentile |
  |---|---|---|---|
  | 12 months | 14% | 18% | 16.6 |
  | 14 months | 22% | 20% | 62.8 |
  | 18 months | 22% | 22% | 41.8 |
  | 24 months | 24% (12 of 49) | 26% | 35.3 |

  (A fresh set of 10,000 slides, so the first line reads 16.6 instead of 16.1.)

  **"No better than an ordinary day" holds at every window. "Fewer crashes than an ordinary day" doesn't,** so we don't claim it.
- **12 of the 15 sales bought back at a higher price.** Two did nearly all the good: October 2000 (SPY fell 30% before the buy-back) and December 2007 (37%).
- **On January 7, 2010 the seller had $65,700 and the holder had $35,300.** An episode made then would have had a different ending. Of the 8 sales since,
  7 bought back higher.

## What cuts against this episode's argument

- **It beat chance on QQQ and on the index since 1928.** Of the 12 versions of the selling rule here, 3 passed and luck
  alone would give fewer than one, though two of the three are the same 98 years of prices. There may be something in slow trends.
- **It beat the steady mix on SPY,** on both money and worst fall. In Episode 2, the same kind of mix matched easing in. Here it didn't. We didn't test
  whether that gap could be luck.
- **The smaller worst fall is real** in this history, and some people would pay for it. The rule still sat through the whole 34% fall of 2020.
- **At the looser 10% bar, crosses look a little worse than an ordinary day** (44% against 37%). They look the same as days that were already down
  that much (44%).

## Limitations

- **Seven crashes is a small number.** The gap between 14% and 18% could easily be luck, in either direction. This shows no sign of a warning. It doesn't
  prove there isn't one.
- **One country's history,** and a very good one for holding.
- **The 200-day windows overlap,** so "any day" is thousands of days but far fewer separate episodes.
- **Taxes are ignored.**
- **Yahoo revises adjusted history** for dividends. A new download can move the last decimals.

## What would change the verdict

- Crosses followed by a 20% fall clearly more often than ordinary days, at more than one window.
- The selling rule beating both chance and holding in both halves, on SPY and on several other markets.
- The next twenty crosses doing what 2000 and 2007 did.

## Reproducing

**In your browser, nothing to install:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep03_death_cross/ep03_death_cross.ipynb) runs
[`ep03_death_cross.ipynb`](ep03_death_cross.ipynb): change the averages, the size of the crash or the window and run it again. It also checks where the two
averages stand today.

**On your machine:**

```bash
python scripts/fetch_data.py                                 # once
python episodes/ep03_death_cross/ep03.py                     # everything
python -m pytest tests/test_ep03.py -q
```

Output lands in `out/ep03/`. If you cached prices for an earlier episode, run `python scripts/fetch_data.py --refresh` first: the code
refuses prices that stop before 2026-12-24.

*Education only. Not financial advice.*
