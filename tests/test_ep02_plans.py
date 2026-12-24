"""Episode 2's scoring: ties are ties, and the summary agrees with a count by hand."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "episodes" / "ep02_dca"))
import ep02  # noqa: E402

from baserate.framework import plans  # noqa: E402


def test_buying_on_day_one_ties_the_lump_sum_exactly():
    r = np.random.default_rng(3)
    p = 100 * np.exp(np.cumsum(r.normal(0.0002, 0.012, 3000)))
    m = plans.Market(pd.bdate_range("2010-01-01", periods=1500), p[::2], p[1::2], np.full(1500, 0.0001))
    s = plans.month_starts(m.index, 12)
    lump, w = plans.lump(m, s, ep02.COST), plans.dip_waits(m, s, 0.05)
    v = plans.buy_after(m, s, w, ep02.COST)
    tie = ~ep02.ahead(v, lump) & ~ep02.ahead(lump, v)
    assert (w == 0).sum() > 10 and tie[w == 0].all() and not tie[w > 0].any()


def test_describe_by_hand():
    v, lump = np.array([1.1, 1.0, 0.9, 1.2]), np.array([1.0, 1.0, 1.0, 1.0])
    d = ep02.describe(v, lump, np.full(4, 0.95), np.array([-.1, -.2, -.3, 0]), pd.bdate_range("2020-01-01", periods=4))
    assert (d["beats_lump_share"], d["ties_lump_share"], d["beats_cash_share"]) == (0.5, 0.25, 0.75)
    assert d["average_gap"] == pytest.approx(0.05 * ep02.STAKE) and d["worst_end"] == pytest.approx(0.9 * ep02.STAKE)
