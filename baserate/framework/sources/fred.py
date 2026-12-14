"""FRED's public CSV: the 3-month Treasury (DGS3MO) as a simple daily rate."""
from __future__ import annotations

import pandas as pd

from ... import data as _data


def dgs3mo_daily(index: pd.DatetimeIndex, refresh: bool = False) -> pd.Series:
    return _data.risk_free_daily(index, refresh=refresh)
