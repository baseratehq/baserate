# BaseRateHQ

[![tests](https://github.com/baseratehq/baserate/actions/workflows/tests.yml/badge.svg)](https://github.com/baseratehq/baserate/actions/workflows/tests.yml)

**What usually happens.**

*Education only. Not financial advice. Nothing here is a recommendation to buy or sell anything.*

Every claim made about trading comes with a number attached — a win rate, a return, a screenshot of a
big trade. Almost none of them come with the one number that makes those meaningful: **how often does
that happen anyway?**

That number is the base rate, and it's the one nobody selling you a strategy puts on screen.

This repository holds the code behind every video. If a result appears in an episode, the script that
produced it is here, it runs on free data anyone can download, and it should reproduce on your machine.
On the cached data it reproduces to the decimal; a fresh download can move the last decimals, because
Yahoo revises its dividend-adjusted history. If a result doesn't reproduce, that's a bug and I want the issue.

---

## Why this exists

Two examples of what a missing base rate does, both from [Episode 0](episodes/ep00_random_traders/):

**"My strategy wins 85% of its trades."** Sounds like evidence. But 10,000 traders who bought SPY on a
dice roll — no signal at all — won **85.6%** of 7.3 million trades, just by setting the stop five times
further away than the target. The win rate was set by the exits, and none of the 10,000 beat simply
holding the index.

**"The results are statistically significant."** One of those dice-roll traders has a per-trade t-stat
of **2.46**, "significant" by the textbook test. It has no edge: it's a coin flip in a market that mostly
went up. Put it next to 10,000 twins with the same exits and random entries and it lands at the
**88th percentile**, unremarkable. The question isn't whether trades beat zero; it's whether they beat the
same rules with random entries.

Neither claim is a lie. Both are useless without the comparison number.

---

## Run it yourself

```bash
git clone https://github.com/baseratehq/baserate.git
cd baserate
python3 -m venv project_env && source project_env/bin/activate
pip install -r requirements.txt

python scripts/fetch_data.py                                  # one-time download, then offline
python -m baserate.framework list                             # the episodes this checkout can run
python -m baserate.framework run ep00 reproduce --charts      # Episode 0's numbers and figures, in out/ep00/
python -m baserate.framework run ep00 verdict --charts        # its three stamps and verdict charts
python -m baserate.framework run ep00 reproduce --seed 7      # new dice: do the numbers move, does the verdict?
python -m baserate.framework run ep01 run                     # Episode 1: every rule, setting and market (~15 min)
python -m baserate.framework run ep02 run                     # Episode 2: every plan, setting and market (~25 min)
python -m baserate.framework run ep03 run                     # Episode 3: every cross, setting and market (under a minute)
```

Python 3.12. Four pinned dependencies (matplotlib only for charts). **No API keys, no paid data, no
accounts.** Prices come from Yahoo
(split- and dividend-adjusted, so total return); the risk-free rate comes from FRED's public CSV. Both
are cached to `data/` on first run, which pins your results so a vendor revision can't silently change
them between runs.

---

## The three tests

Every strategy on the channel gets the same three tests, run by `baserate/framework/`, and a stamp for each.

| stamp | passes when | why this bar |
|---|---|---|
| **Beats chance** | its after-cost return is at or above the 95th percentile of 10,000 *random-entry twins* | the twins trade the same market with the same exits, stops, holding limit, sizing and costs, and enter by dice roll at the same rate. Only the entries differ, so any gap belongs to the entries. Ties fail. |
| **Beats VOO** | it beats buy-and-hold VOO after fees over the whole window **and** each half, **and** still does with costs doubled, **and** still does with every fill one bar late | an edge that needs one lucky half, cheap fills or perfect timing isn't one a viewer can capture |
| **Beats the real-world odds** | it is at or above the 97th percentile of the same twins | in [Chague, De-Losso & Giovannetti](https://ideas.repec.org/p/fgv/eesptd/525.html), 97% of persistent day traders lost money |

VOO starts in September 2010; for windows that start earlier, SPY stands in for it and the charts say so.

How the engine fills orders (identical for the strategy and its twins, tested in `tests/`): entries at the
next open; a gap through the stop or target fills at the open; if one bar touches both, the stop is assumed
to hit first; time exits at the close; costs on every fill (the larger of 2 bps and the cost model); flat days
earn the T-bill rate. A signal on day *t* may only use data through the close of *t − 1*, and every run
checks this by scrambling the future and confirming the past signals don't move.

---

## Episodes

| episode | directory | what it tests |
|---|---|---|
| 0 | [`episodes/ep00_random_traders/`](episodes/ep00_random_traders/) | how a win rate is manufactured by stop/target placement, and 10,000 random traders against buy-and-hold |
| 1 | [`episodes/ep01_quant_equations/`](episodes/ep01_quant_equations/) | the "seven quant equations" (Kelly, Kalman, Hawkes, Hurst, Ornstein-Uhlenbeck, Shannon entropy, Benford), each wrapped in its textbook trading rule and tested against chance on five markets and two pairs |
| 2 | [`episodes/ep02_dca/`](episodes/ep02_dca/) | you have a pile of cash: wait for a dip, spread it over a year, or go all in? 395 start months on SPY, six other markets, and the S&P 500 back to 1928 |
| 3 | [`episodes/ep03_death_cross/`](episodes/ep03_death_cross/) | does a death cross warn of a crash, and does selling on it work? All 50 crosses in the S&P 500 since 1928, and $10,000 in SPY since 1993 |

Each episode's directory has a README of its full findings, limitations included.

---

## How things get tested here

**Test the method, not the person.** Claims get quoted and examined. Nobody's honesty is the subject —
partly because it's unknowable, mostly because whether the method works is the more interesting and more
useful question.

**Costs always.** Gross-only results are how a strategy with no edge shows a profit. Every result is net
of a deliberately pessimistic first-principles model (`baserate/execution.py`).

**Measure the thing that could actually be captured.** If an overnight gap is what *creates* a signal,
the trade is scored open-to-close rather than close-to-close — scoring the gap would pay the strategy
for the move that told it to trade. Most manufactured edges live in exactly that kind of detail.

**Sweep the definition.** If an effect only appears under one precise parameter choice, it's a property
of the parameter, not the market. Every judgement-call parameter is swept, and every value is
reported, not the best one.

**Run the control.** The single most useful test in trading research: apply the rule to entries you know
are worthless. If it "works" on coin flips, it isn't what makes anyone money.

**Publish the failures.** Including the results that undercut the episode's own argument — those are
the most valuable paragraphs in any write-up.

**Limitations go on camera.** Every episode says out loud what it couldn't test, before anyone else
raises it.

---

## Layout

```
baserate/
├── baserate/            # the library every episode shares
│   ├── data.py          #   free keyless market data + on-disk cache
│   ├── metrics.py       #   CAGR, Sharpe, Sortino, max drawdown, beta, alpha, t-stats
│   ├── execution.py     #   pessimistic first-principles cost model
│   ├── framework/       #   the backtest engine, random-entry twins, benchmark, robustness, the three stamps
│   ├── quant/           #   Kalman, Hurst, Ornstein-Uhlenbeck, Shannon entropy, Kelly, Hawkes, Benford
│   └── brand/           #   chart style + fonts (SIL Open Font License)
├── episodes/            # one directory per video, each with its own README of findings
├── scripts/             # entry points
└── tests/               # the statistics are unit-tested against closed-form answers
```

```bash
python -m pytest tests/ -q
```

---

## Corrections

If a script is wrong, a claim is codified unfairly, or a conclusion doesn't follow — **open an issue.**
It gets re-run and the result gets posted either way, including when the correction is inconvenient. A
channel that only publishes results flattering to itself is the thing this channel exists to examine.

## Not advice

Nothing here is investment advice, and nothing here is a strategy recommendation. Several scripts
deliberately construct portfolios and rules that should never be traded — that's the point of them.
Historical results do not predict future returns.

MIT licensed. Use the code for anything.
