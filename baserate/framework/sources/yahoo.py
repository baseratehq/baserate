"""Yahoo daily bars via ``baserate.data`` (yfinance, auto_adjust=True: split- and dividend-adjusted)."""
from __future__ import annotations

import pandas as pd

from ... import data as _data


def daily(ticker: str, refresh: bool = False) -> pd.DataFrame:
    """Full cached daily OHLCV history for ``ticker`` (the cache always holds full history)."""
    return _data.fetch([ticker], start=_data.HISTORY_START.get(ticker, _data.DEFAULT_START),
                       refresh=refresh)[ticker]


def irx_daily(refresh: bool = False) -> pd.Series:
    """Yahoo's 13-week T-bill index (^IRX, annual percent) as a simple daily rate: close / 100 / 252."""
    return daily("^IRX", refresh=refresh)["close"] / 100 / 252
