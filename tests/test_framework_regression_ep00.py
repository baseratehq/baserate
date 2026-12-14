"""Episode 0 regression: the framework's port must reproduce the original simulation bit for bit.

The reference is Episode 0's original code, kept verbatim in tests/reference/ep00_reference.py. Both run on the
same cached data with the same seed, so the comparison is exact (np.array_equal), not a tolerance. The full
10,000-trader comparison against a whole results.json is run by
``episodes/ep00_random_traders/ep00.py reproduce --compare``; this test uses fewer traders to stay fast.

Needs the SPY and ^IRX cache in data/ (run scripts/fetch_data.py, or the episode script, once). Skipped otherwise.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "episodes" / "ep00_random_traders"))

from baserate import data as _data  # noqa: E402

pytestmark = pytest.mark.skipif(not (_data._cache_path("SPY").exists() and _data._cache_path("^IRX").exists()),
                                reason="needs the SPY and ^IRX cache in data/")


@pytest.fixture(scope="module")
def both():
    import ep00
    from baserate.framework.sources import yahoo
    from reference import ep00_reference as R
    spy = yahoo.daily("SPY").loc[ep00.WARMUP:].rename(columns=str.capitalize)
    irx = yahoo.daily("^IRX").loc[ep00.WARMUP:].rename(columns=str.capitalize)["Close"]
    return R, R.prep(spy, irx), ep00, ep00.market()


def test_inputs_identical(both):
    R, ref_df, ep00, md = both
    for k, arr in [("o", md.o), ("h", md.h), ("l", md.l), ("c", md.c), ("atr", md.atr), ("cash", md.cash)]:
        assert np.array_equal(ref_df[k].to_numpy(float), arr), k
    assert list(ref_df.index) == list(md.index)


@pytest.mark.parametrize("ratio", [1.0, 5.0, 8.0])
def test_simulation_bit_for_bit(both, ratio):
    R, ref_df, ep00, md = both
    n = 300
    A = R.simulate(ref_df, n, R.K_TARGET, ratio, np.random.default_rng(R.SEED), keep_curves=True)
    B = ep00.simulate(md, n, ratio, keep_curves=True)
    for name, a, b in [("final", A["final"], B.final), ("mdd", A["mdd"], B.mdd), ("wins", A["wins"], B.wins),
                       ("trades", A["trades"], B.trades), ("trade returns", A["tr"], B.tr_ret),
                       ("exit codes", A["tc"], B.tr_code), ("trade owners", A["tt"], B.tr_path),
                       ("month-end equity", A["mon"], B.mon), ("curves", A["curves"], B.curves)]:
        assert np.array_equal(a, b), name
    assert A["pct_in_market"] == B.pct_in_market
