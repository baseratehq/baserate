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
    spy = yahoo.daily("SPY").loc[ep00.WARMUP:ep00.END].rename(columns=str.capitalize)
    irx = yahoo.daily("^IRX").loc[ep00.WARMUP:ep00.END].rename(columns=str.capitalize)["Close"]
    return R, R.prep(spy, irx), ep00, ep00.market()


def test_inputs_identical(both):
    R, ref_df, ep00, md = both
    for k, arr in [("o", md.o), ("h", md.h), ("l", md.l), ("c", md.c), ("atr", md.atr), ("cash", md.cash)]:
        assert np.array_equal(ref_df[k].to_numpy(float), arr), k
    assert list(ref_df.index) == list(md.index)


def test_window_is_pinned(both):
    """The episode's window ends where the original run did, however much newer data the cache holds."""
    R, ref_df, ep00, md = both
    assert str(md.index[0].date()) == ep00.START and str(md.index[-1].date()) == ep00.END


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


# ---- the viewer's options: --seed and --ratio, and the episode's six figures ------------------------------------

@pytest.fixture(scope="module")
def small(both):
    """reproduce() at 200 traders: the same code path as the episode, fast enough for a test."""
    R, ref_df, ep00, md = both
    keep = ep00.N_TRADERS
    ep00.N_TRADERS = 200
    try:
        runs = {"default": ep00.reproduce(md), "again": ep00.reproduce(md), "seed7": ep00.reproduce(md, seed=7),
                "ratio3": ep00.reproduce(md, ratio=3.0)}
    finally:
        ep00.N_TRADERS = keep
    return ep00, runs


def test_defaults_are_deterministic(small):
    ep00, runs = small
    assert ep00.compare(runs["default"][0], runs["again"][0]) == []


def test_new_seed_changes_the_numbers(small):
    ep00, runs = small
    a, b = runs["default"][0], runs["seed7"][0]
    assert b["meta"]["seed"] == 7 and a["meta"]["seed"] == ep00.SEED
    diffs = {p for p, _, _ in ep00.compare(a, b)}
    assert ".sweep[4].win_rate" in diffs and ".demoB.median_total_return" in diffs
    # same market, so the buy-and-hold benchmark is untouched
    assert a["benchmark"] == b["benchmark"]


def test_ratio_changes_the_headline_only(small):
    ep00, runs = small
    a, b = runs["default"][0], runs["ratio3"][0]
    assert b["meta"]["headline"]["ratio"] == 3.0
    assert a["sweep"] == b["sweep"]                     # the sweep always covers every ratio
    # the demos use the 3:1 rules: their pooled win rate is the sweep's 3:1 win rate
    i3 = [s["ratio"] for s in b["sweep"]].index(3.0)
    assert b["demoA_pooled"]["win_rate"] == b["sweep"][i3]["win_rate"]
    assert a["demoA_pooled"]["win_rate"] != b["demoA_pooled"]["win_rate"]


def test_bad_ratio_is_refused(capsys):
    import ep00
    with pytest.raises(SystemExit):
        ep00.main(["reproduce", "--ratio", "0"])
    assert "--ratio must be positive" in capsys.readouterr().err


def test_six_figures_draw(small, tmp_path):
    import ep00_charts
    ep00, runs = small
    res, plot = runs["seed7"]
    paths = ep00_charts.all_figures(res, plot, tmp_path)
    assert [p.name for p in paths] == ["fig1_winrate_sweep.png", "fig2_demoA_median_vs_voo.png",
                                       "fig3_spaghetti_10000.png", "fig4_survivors_only.png",
                                       "fig5_final_distribution.png", "fig6_streaks_and_persistence.png"]
    assert all(p.stat().st_size > 20_000 for p in paths)
