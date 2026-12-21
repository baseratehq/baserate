"""BaseRateHQ — testing what gets sold to traders, against what usually happens.

The question this library exists to ask: *compared to what?* A winning trade, a backtest, a ten-year
track record — none of them mean anything until you know how often that result occurs by chance. That
comparison number is the base rate, and it is the one thing nobody selling you a strategy puts on screen.

Layout:
    baserate.data        free, keyless, cached market data (Yahoo prices + FRED risk-free)
    baserate.metrics     CAGR / Sharpe / Sortino / max drawdown / beta / Jensen's alpha / t-stats
    baserate.execution   pessimistic first-principles trading-cost model
    episodes/            one directory per video; each script reproduces the numbers on screen
"""

__version__ = "0.1.0"

from . import data, execution, metrics  # noqa: F401

__all__ = ["data", "metrics", "execution"]
