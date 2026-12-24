# Episode 2: Buy the dip, ease in, or all in?

**Claims under test:** *"Don't put it all in now. Wait for a dip."* And its popular cousin: *"Spread it out. Dollar-cost averaging is
safer and smarter."*

*Education only. Not financial advice.*

## The short answer

On SPY, over 395 start months, **waiting for a 5% dip finished ahead of going all in more often than it finished behind, and still made
less money on average.** Its timing beat chance. It didn't beat doing nothing. Waiting for 10% or 20%, or spreading the money over a year,
trailed by more.

## The steelman

- Nobody knows if tomorrow is the top. Spreading purchases limits the damage of terrible timing, and the results below show that it does.
- A plan you stick to beats a better plan you abandon. If easing in is what gets someone to invest at all, compare it with never
  investing: it beat staying in T-bills in 76% of start months.
- **Investing from each paycheck is a different thing.** That money goes in as soon as it arrives. This episode is only about a pile of
  cash you already have.

## Method

The rules, settings, markets and stamps were **frozen and recorded before any run on market data for this question**. One change was made
after that and before the run: the first design of the chance test was too lenient on made-up prices, so it was replaced (below).

| | |
|---|---|
| Stake | $12,000, starting on the first trading day of a month. Every possible start month is run. |
| All in | Everything on day one. This is "doing nothing": buy, then hold. |
| Buy the dip | Hold cash until a close 5%, 10% or 20% below the highest close of the past 252 trading days, then all in at the next open. If the market is already in a dip, that's day one. If no dip comes within 12 months, all in at the deadline. Default 10%. |
| Easing in (DCA) | Equal parts on the first trading day of each month, for 12 months by default; also 3, 6 and 24 months, and 12 months split weekly. |
| 54% in today | What easing in holds on average over the year (13/24), invested from day one and rebalanced monthly, with the rest in T-bills. |
| When they're compared | The day the plan ends. By then all in, the dip and easing in are all fully invested, so the percentage gap between them is locked in from there (before taxes). |
| Data | Yahoo daily bars, split- and dividend-adjusted (total return); FRED's 3-month T-bill (DGS3MO) for waiting cash. Free, no key. |
| Windows | Start months from each fund's first full month (SPY February 1993) to December 2025. Prices end 2026-12-11, fixed in `ep02.py`. |
| Costs | 2 bps a side. |
| Benchmark | All in, in the same market. For the "beats VOO" stamp that means SPY, which stands in for VOO: VOO started in September 2010. |

### The three stamps

- **Beats chance** (dip rules only). The same real days are shuffled into 10,000 *scrambled markets*, in blocks averaging 21 trading days,
  and the whole dip rule is run again on each. The score is what the rule's timing earned: its average result, less what the same waits
  would have earned if dealt to every start month alike. Passing means landing at or above the 95th percentile.
- **Beats VOO.** A higher average than all in over the full window, in each half of the start months, with costs doubled, and with every
  purchase a day late.
- **Beats the real-world odds** (dip rules only). At or above the 97th percentile of the same scrambled markets.

**Easing in gets "makes no prediction" on chance and real-world odds.** It has no timing to test: put each part in on a random month
instead and the average is the same, by arithmetic.

**The chance test was checked first on made-up prices with no signal.** The original design, which dealt the rule's own waits to different
start months, let about 7-12% of rules past a 5% bar, so it was replaced. The replacement passed 3.0-6.0% (400 markets of each of two kinds).

## Results

### SPY, 12 months, 395 start months

| plan | average after 12 months | against all in | ahead / tied / behind | average of the worst 5% | worst start | beats chance | beats VOO | real-world odds |
|---|---|---|---|---|---|---|---|---|
| All in on day one | $13,451 | | | $8,505 | $6,692 | | | |
| Wait for a 5% dip | $13,368 | −$83 | 40% / 33% / 27% | $8,578 | $6,692 | PASS (99.4) | FAIL | PASS |
| Wait for a 10% dip (default) | $12,876 | −$575 | 34% / 18% / 49% | $8,704 | $6,692 | FAIL (52.4) | FAIL | FAIL |
| Wait for a 20% dip | $12,462 | −$989 | 25% / 7% / 69% | $9,432 | $7,286 | FAIL (22.2) | FAIL | FAIL |
| Spread over 12 months (default) | $12,914 | −$537 | 24% / 0% / 76% | $9,797 | $7,881 | makes no prediction | FAIL | makes no prediction |
| *54% in today, rest in T-bills* | $12,916 | −$535 | | | $8,888 | | | |
| *T-bills only* | $12,311 | −$1,140 | | | | | | |

The number beside each stamp is the percentile among 10,000 scrambled markets. The 395 windows overlap: they cover about **33 separate
years**. 95% ranges for the gap to all in, from a block bootstrap: 5% dip −$238 to +$56; 10% dip −$942 to −$231; 20% dip −$1,510 to −$458;
easing in −$806 to −$229. **The 5% dip's shortfall is within noise. The others aren't.**

### Every dip rule, every market

Percentile among 10,000 scrambled markets, then the average gap to all in on $12,000. **Bold** percentiles pass "beats chance". **Bold**
gaps beat all in on all five checks.

| market | start months | 5% dip | 10% dip | 20% dip |
|---|---|---|---|---|
| SPY | 395 | **99.4**, −$83 | 52.4, −$575 | 22.2, −$989 |
| QQQ | 321 | 81.1, −$114 | **97.2**, −$156 | 28.3, −$1,041 |
| IWM | 307 | 94.6, **+$28** | 91.5, −$34 | **97.4**, −$72 |
| TLT | 281 | 55.4, +$6 | 46.5, −$64 | 20.7, −$292 |
| GLD | 253 | 16.9, −$120 | 1.9, −$751 | 30.2, −$1,096 |
| EWJ | 357 | 4.8, −$60 | 82.7, **+$110** | 30.5, −$191 |
| EFA | 292 | 83.9, −$20 | **96.6**, −$8 | 94.4, −$185 |

### Every easing-in schedule, every market

Average gap to all in, and how often easing in finished ahead.

| market | 3 months | 6 months | 12 months | 12 months, weekly | 24 months |
|---|---|---|---|---|---|
| SPY | −$89 (36%) | −$232 (31%) | −$537 (24%) | −$589 (23%) | −$1,230 (19%) |
| QQQ | −$113 (38%) | −$296 (32%) | −$682 (27%) | −$737 (27%) | −$1,365 (23%) |
| IWM | −$81 (41%) | −$208 (40%) | −$457 (40%) | −$475 (41%) | −$924 (33%) |
| TLT | −$23 (48%) | −$59 (47%) | −$132 (45%) | −$111 (46%) | −$305 (39%) |
| GLD | −$94 (44%) | −$250 (37%) | −$625 (34%) | −$674 (35%) | −$1,348 (30%) |
| EWJ | −$21 (45%) | −$59 (46%) | −$143 (46%) | −$130 (47%) | −$233 (41%) |
| EFA | −$65 (39%) | −$173 (38%) | −$378 (36%) | −$392 (35%) | −$762 (33%) |

All 35 trail all in on average. The longer the schedule, the bigger the gap.

### Back to 1928

The S&P 500 index without dividends, 1,176 start months, filled at the close. Missing dividends flatter every plan that waits, so it is
run twice: waiting cash earning T-bills, and earning nothing.

| plan | T-bills earned while waiting | no interest | percentile (T-bills / no interest) |
|---|---|---|---|
| 5% dip | −$40 | −$101 | 94.9 / 95.9 |
| 10% dip | −$299 | −$492 | 34.8 / 32.7 |
| 20% dip | −$408 | −$747 | 53.7 / 42.4 |
| spread over 12 months | −$274 | −$465 | n/a / n/a |

The worst month to go all in was July 1931: $12,000 became $3,662. Easing in from the same month ended at $6,646. Losing half or more in
12 months happened in 8 of 1,176 start months, all of them in 1930 or 1931.

## Findings

1. **The dip that wins and loses.** When the 5% rule finished ahead, it was by $488 on average. When it finished behind, it was by $1,022.
   The wins are a slightly better price. The losses are the months the market left without you.
2. **Good timing that couldn't pay for the wait.** Waiting that long at random costs about $256 against all in. The rule's timing earned
   back $173.
3. **A big dip mostly doesn't come.** No 20% dip within the year in 77% of SPY start months, and no 10% dip in 39%.
4. **A dip isn't a floor.** The worst SPY month to go all in was March 2008: $12,000 became $6,692. The market was already down more than
   10%, so the 5% and 10% dip buyers bought that same morning and got the same $6,692.
5. **Easing in did soften the worst cases.** Starting in September 2008 it ended at $13,524, against $9,660 for all in.
6. **That safety came from holding cash, not from the schedule.** Putting 54% in on day one averaged within $2 of easing in, with a
   narrower spread of results (standard deviation $1,092 against $1,181) and a better worst case ($8,888 against $7,881). Easing in was
   the more spread out of the two in all seven markets, by 6-18%.

## What cuts against this episode's argument

- **Four of 21 dip rules beat chance; luck predicts about one.** With every market shuffled together, luck alone gives four or more about
  5% of the time (added after the run). That hints at real dip timing in stocks. No single rule passes in more than two markets, and all
  four still trailed all in.
- **Two dip rules beat all in on all five checks:** 5% on IWM (+$28) and 10% on EWJ, Japan (+$110). Neither beat chance, and both ranges
  include zero. **None of the 21 passed both tests.**
- **The default rule was 10%, not 5%.** The headline is about the best of the three on SPY, so all three are shown.
- **Since 1928 the 5% dip sits right on the line:** 94.9 with T-bill interest, 95.9 without.

## Limitations

- **One history per market**, mostly from strong decades, and funds that survived.
- **Taxes are ignored.**
- **12-month plans.** After that, easing in is fully invested and the 54% mix isn't, so those two part ways.
- **Waiting cash earns T-bill interest here.** If it earns nothing, easing in's average gap on SPY grows from −$537 to −$681.
- **An average isn't a promise.** It says nothing about which month you're in.
- **Yahoo revises adjusted history** for dividends. A new download can move the last decimals.

## What would change the verdict

- A dip rule that beats chance **and** all in, in several markets, in both halves.
- Easing in beating the 54% mix on both the average and the spread.
- The four dip rules that beat chance doing it again on markets this episode didn't use, with the rules frozen first.

## Reproducing

**In your browser, nothing to install:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep02_dca/ep02_dca.ipynb) runs
[`ep02_dca.ipynb`](ep02_dca.ipynb): change the dip, the dates or the costs and run it again.

**On your machine:**

```bash
python scripts/fetch_data.py                                 # once
python -m baserate.framework run ep02 run                    # every plan, setting and market (about 25 minutes)
python -m baserate.framework run ep02 extras                 # ahead / tied / behind, and how often luck gives four passes
python -m baserate.framework run ep02 calibrate              # the chance test on made-up prices with no signal
python -m pytest tests/test_plans.py tests/test_ep02_plans.py -q
```

Output lands in `out/ep02/`. If you cached prices for an earlier episode, run `python scripts/fetch_data.py --refresh` first: the code
refuses prices that stop before 2026-12-11.

**Code:** the runner is [`ep02.py`](ep02.py); the plans, dip rules and scrambled markets are in
[`baserate/framework/plans.py`](../../baserate/framework/plans.py).

*Education only. Not financial advice.*
