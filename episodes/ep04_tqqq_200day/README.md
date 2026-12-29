# Episode 4: the TQQQ 200-day rule

**Claim under test:** *"Own TQQQ while the Nasdaq is above its 200-day average. Go to cash when it's below. It turns $10,000 into millions."*

*Education only. Not financial advice.*

## The short answer

**The rule beats chance, by a hair, and the dot-com crash is why.** $10,000 from March 1999 became $754,000. Of 10,000 random timers with the same
stretches in and out, 472 did better. Our limit is 500.

**On the real fund, which began in 2010, it didn't.** The rule made $731,000 there. The middle random timer made $1.1 million, 7,254 of the 10,000 beat
the rule, and simply holding made $2.8 million.

**Think of it as crash insurance.** It still fell 94.5% on the way, and took almost 18 years to get back to its March 2000 high.

## The steelman

- A fund that makes three times the day's move is hurt most by long slides and choppy markets. The idea is that both tend to happen below the
  200-day average, so stepping aside there keeps the good part of the leverage.
- [Gayed and Bilello (2016)](https://cmtassociation.org/wp-content/uploads/2025/08/2016-gayed-bilello.pdf), a Charles H. Dow Award paper, made that
  argument for the S&P 500.
- **From every start month we tried, the rule ended ahead of an S&P 500 fund and of QQQ.**

## Method

The rules, settings, model limits and predictions were **written down and locked before the test was run**. We weren't blind: we had seen other people's
results for similar rules, and our own Episode 3 result on QQQ.

| | |
|---|---|
| Signal | The Nasdaq 100 index closes at or above the average of its last 200 closes. Known at the close, traded at the next open. |
| In / out | TQQQ / 3-month T-bills (FRED `DGS3MO`) |
| Window | March 11, 1999 to December 24, 2026, fixed in advance |
| Costs | 2 bps a side. **Taxes are ignored, and 97 taxable sales would hurt.** |
| Data | Yahoo daily bars (adjusted for splits and dividends) and FRED. Free, no key. |

### The model before February 11, 2010

TQQQ's prices start there. Before that we use three times QQQ's daily move, less the cost of borrowing twice the money (T-bill rate plus 0.40% a year)
and a 0.95% yearly fee. Those two numbers are our assumptions, set in advance. The model had to match the real fund afterwards or be dropped:

| | needed | got |
|---|---|---|
| correlation of daily moves, 4,243 days | 0.99 | **0.999** |
| yearly growth | within 1 point | **39.5% against 39.3%** |

### Chance, and the three stamps

A random timer takes the rule's own stretches in the fund and out of it, and deals them out in a random order. Same lengths, same number of trades,
same costs. Only the dates differ.

- **Beats chance:** at or above the 95th percentile of 10,000 timers.
- **Beats VOO:** more money than an S&P 500 fund over the whole window and in both halves, and with costs doubled, and with every trade a day late.
  SPY stands in before September 2010.
- **Beats the real-world odds:** at or above the 97th percentile.

## Results: $10,000 from March 11, 1999

| | ends with | a year | worst fall | worth at that low | longest wait for a new high |
|---|---|---|---|---|---|
| **The 200-day rule** | **$753,953** | 16.9% | −94.5% | $3,678 | 17.8 years |
| QQQ | $157,488 | 10.4% | −83.0% | $3,899 | 14.9 years |
| S&P 500 fund | $93,158 | 8.4% | −55.2% | $6,178 | 6.6 years |
| Steady mix, 74% TQQQ | $82,923 | 7.9% | −99.5% | $243 | 21.4 years |
| Hold TQQQ | $16,776 | 1.9% | −99.98% | $15 | 26.7 years, still waiting |

| stamp | result |
|---|---|
| Beats chance | **PASS** (95.3; needs 95) |
| Beats VOO | **FAIL.** In the first half, to January 2013, the rule made 0.2% and the S&P 500 fund 48%. It passes the other checks |
| Beats the real-world odds | **FAIL** (95.3; needs 97) |

The middle random timer ended with $13,988, and 44% of them ended below $10,000. Four other sets of 10,000 timers put the rule between 95.2 and 95.3.

### The real fund alone, from February 11, 2010

| | ends with | worst fall |
|---|---|---|
| Hold TQQQ | $2,833,280 | −82% |
| Steady mix, 83% TQQQ | $1,698,007 | −74% |
| Middle random timer | $1,144,612 | |
| **The 200-day rule** | **$730,944** | −58% |
| S&P 500 fund | $93,907 | −34% |

### Every version

| version | percentile | beats chance | beats VOO test |
|---|---|---|---|
| **200 days** | **95.3** | **yes** | no |
| 50 days | 95.6 | yes | yes |
| 100 days | 90.9 | no | yes |
| 150 days | 94.2 | no | no |
| 250 days | 94.1 | no | yes |
| 300 days | 91.8 | no | yes |
| Real fund only, from 2010 | 27.5 | no | yes |
| S&P 500, 2x, from 1993 (the paper's idea, with a modelled fund before 2006) | 71.4 | no | no |
| Nasdaq 100 without dividends, 3x model, from 1986 | 93.6 | no | yes |
| Borrowing at T-bills + 0% / + 1% | 95.2 / 95.3 | yes / yes | no / no |

## Findings

1. **It passes, but only just.** Two of six averages clear the bar and the rest land between 91 and 94. With this many versions, a narrow pass isn't
   strong evidence.
2. **The first half was a round trip to nowhere.** $10,000 was $67,359 in March 2000, $3,678 in March 2003, and $10,022 at the end of January 2013.
3. **The steady mix loses badly since 1999 and wins easily since 2010.** The signal is worth having if there's a crash like 2000, and costs you if there
   isn't.

**Found after the test, so a clue and not proof** (`extras.json`):

4. **Four sales out of 97 did the work.** The fund fell 97%, 80%, 76% and 59% while the rule was out from September 2000, January 2002, September 2008 and
   April 2022. The next best sale missed a 9% fall. Three of the four are in the modelled years.
5. **74 of the 97 sales bought back at a higher price,** and 62 lasted a week or less.
6. **It isn't all one way since 2010.** In the 2010s the rule made 6.8 times the money and holding made 42.9. Since 2020 it's 8.6 against 5.3.

## What cuts against this episode's argument

- **It did pass.** The bar was set in advance and the rule cleared it.
- **It ended ahead of the S&P 500 fund and QQQ from all 274 start months** with at least five years to run. They all finish on the same day, after a
  great run for the Nasdaq, so they aren't 274 separate tests.
- **The worst fall was smaller than holding's** in both windows.
- The 1986 version scores 93.6, close to the line on a longer history.

## Limitations

- **The dot-com years are a model.** It matches the real fund closely since 2010, but nobody could buy it then, and a real fund might not have survived.
- **One index, picked because it did well.** People ask about TQQQ because the Nasdaq boomed.
- **Four events decide the result.** That's a very small sample.
- **The end date matters.** The rule's account was $1.29 million on June 2, 2026.
- **Taxes are ignored,** and Yahoo revises adjusted history, so a new download can move the last decimals.

## What would change the verdict

- A clear pass on the real fund alone, once it has lived through a long crash.
- Neighbouring averages passing too, not just 50 and 200.
- The same rule beating chance on other countries' leveraged funds.

## Predictions, scored

Written before the run, all five came true: far ahead of holding TQQQ since 1999, a fall of more than 90%, beats chance, fails "Beats VOO", beats the steady
mix. The third was close, and the fifth is only true from 1999.

One correction: the two borrowing-cost checks first fell back to the real fund by mistake and showed nothing. Fixed and rerun. No other number changed.

## Reproducing

**In your browser, nothing to install:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep04_tqqq_200day/ep04_tqqq_200day.ipynb) runs
[`ep04_tqqq_200day.ipynb`](ep04_tqqq_200day.ipynb): change the average or the borrowing cost and run it again.

**On your machine:**

```bash
python scripts/fetch_data.py                                 # once
python episodes/ep04_tqqq_200day/ep04.py                     # everything, under a minute
python -m pytest tests/test_ep04.py -q
```

Output lands in `out/ep04/`. If you cached prices for an earlier episode, run `python scripts/fetch_data.py --refresh` first: the code
refuses prices that stop before 2026-12-24.

*Education only. Not financial advice.*
