<p align="center">
<a href="https://www.baseratehq.com"><img src=".github/images/banner.svg" alt="BaseRateHQ. Every trading claim, tested against chance." width="100%"></a>
</p>

<p align="center">
<a href="https://www.youtube.com/@baseratehq"><img src=".github/images/btn_youtube.svg" alt="Watch on YouTube" height="40"></a>&nbsp;
<a href="https://www.baseratehq.com"><img src=".github/images/btn_website.svg" alt="baseratehq.com" height="40"></a>&nbsp;
<a href="https://baseratehq.substack.com"><img src=".github/images/btn_newsletter.svg" alt="Free newsletter" height="40"></a>
</p>

Every claim about trading comes with a number: a win rate, a return, a screenshot of a big trade. Almost none
come with the one number that makes it mean something: **how often does that happen anyway?** That number is the
base rate.

This is the code behind every video. It runs on free data, and it should reproduce on your machine. If it
doesn't, that's a bug and I want the issue.

[![tests](https://github.com/baseratehq/baserate/actions/workflows/tests.yml/badge.svg)](https://github.com/baseratehq/baserate/actions/workflows/tests.yml) &nbsp;*Education only. Not financial advice.*

<p><img src=".github/images/random_traders.png" alt="Histogram of 10,000 random traders by total return, 2006 to 2026. Their median is +108% and the best is +683%. Buying and holding SPY made +722%. None of the 10,000 beat it." width="100%"></p>

These traders bought SPY on a dice roll and won **85.6%** of 7.3 million trades, only because the stop sat five
times further away than the target. A high win rate says nothing until you compare it with chance.
(With the stop six or eight times as far away, 4 and 12 of the 10,000 did beat SPY.)

## Episodes

<table>
<tr>
<td width="360" valign="top"><a href="https://youtu.be/ytEltsQ_x14"><img src=".github/images/ep04.webp" alt="Watch Episode 4: The TQQQ 200-Day Rule vs 10,000 Random Timers" width="340"></a></td>
<td valign="top">
<b>Episode 4. The TQQQ 200-Day Rule vs 10,000 Random Timers</b><br><br>
<b>The claim:</b> "Own TQQQ above the 200-day average. Go to cash below it."<br>
<b>What we found:</b> Since 1999, 472 of 10,000 random timers did better, so it beats chance, just. On the real fund, since 2010, 7,254 did.<br><br>
Chance <img src=".github/images/pass.svg" alt="PASS" height="22"> &nbsp; VOO <img src=".github/images/fail.svg" alt="FAIL" height="22"> &nbsp; Real-world odds <img src=".github/images/fail.svg" alt="FAIL" height="22"><br><sub>TQQQ's prices start in 2010. Before that it's our model.</sub><br><br>
<a href="https://youtu.be/ytEltsQ_x14">Watch</a> &nbsp;·&nbsp; <a href="https://baseratehq.substack.com/p/the-tqqq-200-day-rule-vs-10000-random">Read</a> &nbsp;·&nbsp; <a href="https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep04_tqqq_200day/ep04_tqqq_200day.ipynb">Run it in your browser</a> &nbsp;·&nbsp; <a href="episodes/ep04_tqqq_200day/">Full results</a>
</td>
</tr>
<tr>
<td width="360" valign="top"><a href="https://youtu.be/RKZCsFOg_ds"><img src=".github/images/ep03.webp" alt="Watch Episode 3: The Death Cross &quot;Always&quot; Comes Before a Crash. We Counted." width="340"></a></td>
<td valign="top">
<b>Episode 3. The Death Cross "Always" Comes Before a Crash. We Counted.</b><br><br>
<b>The claim:</b> "This always happens before a crash. Sell."<br>
<b>What we found:</b> Since 1928, 7 of 50 crosses were followed by a 20% fall within a year (14%), against 18% for any day at all.<br><br>
Chance <img src=".github/images/fail.svg" alt="FAIL" height="22"> &nbsp; VOO <img src=".github/images/fail.svg" alt="FAIL" height="22"> &nbsp; Real-world odds <img src=".github/images/fail.svg" alt="FAIL" height="22"><br><br>
<a href="https://youtu.be/RKZCsFOg_ds">Watch</a> &nbsp;·&nbsp; <a href="https://baseratehq.substack.com/p/the-death-cross-always-comes-before">Read</a> &nbsp;·&nbsp; <a href="https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep03_death_cross/ep03_death_cross.ipynb">Run it in your browser</a> &nbsp;·&nbsp; <a href="episodes/ep03_death_cross/">Full results</a>
</td>
</tr>
<tr>
<td width="360" valign="top"><a href="https://youtu.be/znqMsrgx4xk"><img src=".github/images/ep02.webp" alt="Watch Episode 2: We Waited for the Dip 395 Times. Here's What It Cost." width="340"></a></td>
<td valign="top">
<b>Episode 2. We Waited for the Dip 395 Times. Here's What It Cost.</b><br><br>
<b>The claim:</b> "Don't put it all in now. Wait for a dip."<br>
<b>What we found:</b> Waiting for a 5% dip beat luck, and still ended $83 behind going all in, on average. Bigger dips trailed by more.<br><br>
Chance <img src=".github/images/pass.svg" alt="PASS" height="22"> &nbsp; VOO <img src=".github/images/fail.svg" alt="FAIL" height="22"> &nbsp; Real-world odds <img src=".github/images/pass.svg" alt="PASS" height="22"><br><sub>Stamps are for the 5% dip. The 10% and 20% dips failed all three.</sub><br><br>
<a href="https://youtu.be/znqMsrgx4xk">Watch</a> &nbsp;·&nbsp; <a href="https://baseratehq.substack.com/p/we-waited-for-the-dip-395-times-heres">Read</a> &nbsp;·&nbsp; <a href="https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep02_dca/ep02_dca.ipynb">Run it in your browser</a> &nbsp;·&nbsp; <a href="episodes/ep02_dca/">Full results</a>
</td>
</tr>
<tr>
<td width="360" valign="top"><a href="https://youtu.be/Y_2_uJ-lqAI"><img src=".github/images/ep01.webp" alt="Watch Episode 1: 7 Quant Equations. 139 Tests. 0 Beat Doing Nothing." width="340"></a></td>
<td valign="top">
<b>Episode 1. 7 Quant Equations. 139 Tests. 0 Beat Doing Nothing.</b><br><br>
<b>The claim:</b> "Seven public equations are the whole quant stack."<br>
<b>What we found:</b> None of the 139 settings beat doing nothing. 2 beat chance, where luck alone would give about 7.<br><br>
Chance 2 of 139 &nbsp; VOO <img src=".github/images/fail.svg" alt="FAIL" height="22"> &nbsp; Real-world odds 2 of 139<br><br>
<a href="https://youtu.be/Y_2_uJ-lqAI">Watch</a> &nbsp;·&nbsp; <a href="https://baseratehq.substack.com/p/7-quant-equations-139-tests-0-beat">Read</a> &nbsp;·&nbsp; <a href="https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep01_quant_equations/ep01_quant_equations.ipynb">Run it in your browser</a> &nbsp;·&nbsp; <a href="episodes/ep01_quant_equations/">Full results</a>
</td>
</tr>
<tr>
<td width="360" valign="top"><a href="https://youtu.be/2XnWqmZCfv4"><img src=".github/images/ep00.webp" alt="Watch Episode 0: We Built an 86% Win-Rate Strategy With a Dice Roll" width="340"></a></td>
<td valign="top">
<b>Episode 0. We Built an 86% Win-Rate Strategy With a Dice Roll</b><br><br>
<b>The claim:</b> "My system wins 85% of its trades."<br>
<b>What we found:</b> Dice-roll traders won 85.6% of their trades, just by placing the stop five times further away than the target.<br><br>
Chance <img src=".github/images/fail.svg" alt="FAIL" height="22"> &nbsp; VOO <img src=".github/images/fail.svg" alt="FAIL" height="22"> &nbsp; Real-world odds <img src=".github/images/fail.svg" alt="FAIL" height="22"><br><br>
<a href="https://youtu.be/2XnWqmZCfv4">Watch</a> &nbsp;·&nbsp; <a href="https://baseratehq.substack.com/p/we-built-an-86-win-rate-strategy">Read</a> &nbsp;·&nbsp; <a href="https://colab.research.google.com/github/baseratehq/baserate/blob/main/episodes/ep00_random_traders/ep00_random_traders.ipynb">Run it in your browser</a> &nbsp;·&nbsp; <a href="episodes/ep00_random_traders/">Full results</a>
</td>
</tr>
</table>

Newest first. Each folder has the full findings, limitations included.

## The three tests

Every strategy on the channel gets the same three tests, run by `baserate/framework/`, and a stamp for each.

| stamp | passes when | why this bar |
|---|---|---|
| **Beats chance** | its after-cost return is at or above the 95th percentile of 10,000 *random-entry twins* | the twins trade the same market with the same exits, stops, holding limit, sizing and costs, and enter by dice roll at the same rate. Only the entries differ, so any gap belongs to the entries. Ties fail. |
| **Beats VOO** | it beats buy-and-hold VOO after fees over the whole window **and** each half, **and** still does with costs doubled, **and** still does with every fill one bar late | an edge that needs one lucky half, cheap fills or perfect timing isn't one a viewer can capture |
| **Beats the real-world odds** | it is at or above the 97th percentile of the same twins | in [Chague, De-Losso & Giovannetti](https://ideas.repec.org/p/fgv/eesptd/525.html), 97% of persistent day traders lost money |

VOO starts in September 2010; for windows that start earlier, SPY stands in for it and the charts say so.

<details>
<summary><b>How the engine fills orders</b></summary>
<br>

How the engine fills orders (identical for the strategy and its twins, tested in `tests/`): entries at the
next open; a gap through the stop or target fills at the open; if one bar touches both, the stop is assumed
to hit first; time exits at the close; costs on every fill (the larger of 2 bps and the cost model); flat days
earn the T-bill rate. A signal on day *t* may only use data through the close of *t − 1*, and every run
checks this by scrambling the future and confirming the past signals don't move.

</details>

## Run it yourself

Nothing to install: every episode above has a link that runs it in your browser, on Google Colab's free tier.
On your own machine:

```bash
git clone https://github.com/baseratehq/baserate.git
cd baserate
python3 -m venv project_env && source project_env/bin/activate
pip install -r requirements.txt

python scripts/fetch_data.py                                  # one-time download, then offline
python -m baserate.framework run ep00 reproduce --charts       # Episode 0, results in out/ep00/
```

Python 3.12. Four pinned dependencies (matplotlib only for charts). **No API keys, no paid data, no
accounts.** Prices come from Yahoo
(split- and dividend-adjusted, so total return); the risk-free rate comes from FRED's public CSV. Both
are cached to `data/` on first run, which pins your results so a vendor revision can't silently change
them between runs.

<details>
<summary><b>Every episode's command</b></summary>
<br>

```bash
python -m baserate.framework list                             # the episodes this checkout can run
python -m baserate.framework run ep00 reproduce --charts      # Episode 0's numbers and figures, in out/ep00/
python -m baserate.framework run ep00 verdict --charts        # its three stamps and verdict charts
python -m baserate.framework run ep00 reproduce --seed 7      # new dice: do the numbers move, does the verdict?
python -m baserate.framework run ep01 run                     # Episode 1: every rule, setting and market (~15 min)
python -m baserate.framework run ep02 run                     # Episode 2: every plan, setting and market (~25 min)
python -m baserate.framework run ep03 run                     # Episode 3: every cross, setting and market (under a minute)
python -m baserate.framework run ep04 run                     # Episode 4: every average, the real fund and 10,000 random timers (under a minute)
```

On the cached data the numbers reproduce to the decimal. A fresh download can move the last decimals, because Yahoo
revises its dividend-adjusted history.

</details>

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

<details>
<summary><b>Why a t-stat isn't enough</b></summary>
<br>

**"The results are statistically significant."** One of those dice-roll traders has a per-trade t-stat
of **2.46**, "significant" by the textbook test. It has no edge: it's a coin flip in a market that mostly
went up. Put it next to 10,000 twins with the same exits and random entries and it lands at the
**88th percentile**, unremarkable. The question isn't whether trades beat zero; it's whether they beat the
same rules with random entries.

</details>

<details>
<summary><b>What's in each folder</b></summary>
<br>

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

</details>

## Corrections

If a script is wrong, a claim is codified unfairly, or a conclusion doesn't follow — **open an issue.**
It gets re-run and the result gets posted either way, including when the correction is inconvenient. A
channel that only publishes results flattering to itself is the thing this channel exists to examine.

## Not advice

Nothing here is investment advice, and nothing here is a strategy recommendation. Several scripts
deliberately construct portfolios and rules that should never be traded — that's the point of them.
Historical results do not predict future returns.

MIT licensed. Use the code for anything.
