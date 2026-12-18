"""The seven-equations toolkit, checked against closed-form answers and known processes."""
import numpy as np
import pytest

from baserate.quant import entropy, hurst, kalman, kelly, ou


# ---- Kalman --------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("q", [0.001, 0.01, 0.1, 1.0])
def test_kalman_steady_gain_solves_its_equation(q):
    k = kalman.steady_gain(q)
    assert 0 < k < 1 and k * k / (1 - k) == pytest.approx(q)


def test_kalman_gain_converges_and_the_filter_becomes_an_ema():
    rng = np.random.default_rng(0)
    y = np.cumsum(rng.normal(size=600)) + rng.normal(size=600)
    est, gain = kalman.local_level(y, 0.01)
    k = kalman.steady_gain(0.01)
    assert gain[-1] == pytest.approx(k, rel=1e-9)
    ema = est[300]
    for t in range(301, 600):
        ema = ema + k * (y[t] - ema)
    assert est[-1] == pytest.approx(ema, rel=1e-8)


def test_kalman_ema_span_matches_pandas_alpha():
    for q in (0.003, 0.03):
        assert 2 / (kalman.ema_span(q) + 1) == pytest.approx(kalman.steady_gain(q))


# ---- Hurst ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("n", [8, 16, 64, 256])
def test_anis_lloyd_matches_simulated_noise(n):
    rng = np.random.default_rng(n)
    sim = np.mean([hurst._rs(rng.normal(size=n), n) for _ in range(20_000)])
    assert hurst.expected_rs_iid(n) == pytest.approx(sim, rel=0.01)


def test_hurst_of_white_noise_is_one_half_after_correction_and_high_before():
    rng = np.random.default_rng(1)
    xs = [rng.normal(size=512) for _ in range(300)]
    corrected = np.mean([hurst.hurst(x) for x in xs])
    plain = np.mean([hurst.hurst(x, corrected=False) for x in xs])
    assert corrected == pytest.approx(0.5, abs=0.03)
    assert plain > corrected + 0.03                   # the small-sample bias the correction removes


def _fgn(h, n, rng):
    """Fractional Gaussian noise with Hurst h, exactly, by Cholesky of its autocovariance."""
    k = np.arange(n)
    gamma = 0.5 * (np.abs(k + 1) ** (2 * h) - 2 * np.abs(k) ** (2 * h) + np.abs(k - 1) ** (2 * h))
    cov = gamma[np.abs(k[:, None] - k[None, :])]
    return np.linalg.cholesky(cov) @ rng.normal(size=n)


def test_hurst_separates_trending_from_mean_reverting_series():
    rng = np.random.default_rng(2)
    hi = np.mean([hurst.hurst(_fgn(0.8, 512, rng)) for _ in range(40)])
    lo = np.mean([hurst.hurst(_fgn(0.3, 512, rng)) for _ in range(40)])
    assert hi > 0.65 and lo < 0.42


def test_rolling_hurst_uses_only_the_trailing_window():
    rng = np.random.default_rng(3)
    x = rng.normal(size=300)
    a = hurst.rolling(x, 64)
    x2 = x.copy(); x2[200:] = rng.normal(size=100)
    b = hurst.rolling(x2, 64)
    assert np.isnan(a[:63]).all() and np.allclose(a[63:200], b[63:200])


# ---- Ornstein-Uhlenbeck --------------------------------------------------------------------------------------------

def test_ou_half_life_formula():
    assert ou.half_life(0.9) == pytest.approx(np.log(2) / -np.log(0.9))
    assert ou.half_life(0.5) == pytest.approx(1.0)


def test_ou_fit_recovers_a_known_ar1():
    rng = np.random.default_rng(4)
    b, mu, n = 0.95, 2.0, 40_000
    x = np.empty(n); x[0] = mu
    for t in range(1, n):
        x[t] = mu * (1 - b) + b * x[t - 1] + rng.normal(0, 0.1)
    f = ou.fit(x)
    assert f["b"] == pytest.approx(b, abs=0.005)
    assert f["half_life"] == pytest.approx(ou.half_life(b), rel=0.1)
    assert f["mean"] == pytest.approx(mu, abs=0.05)


def test_ou_fit_on_a_trending_series_reports_no_reversion():
    assert ou.fit(np.arange(100.0) * 1.01 ** np.arange(100))["half_life"] is None


# ---- Shannon entropy -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("p,h", [([1] * 8, 3.0), ([1], 0.0), ([1, 1], 1.0), ([1, 1, 1, 1], 2.0), ([3, 0, 1], 0.811278)])
def test_shannon_known_values(p, h):
    assert entropy.shannon(p) == pytest.approx(h, abs=1e-6)


def test_pattern_codes_read_up_down_days_as_binary():
    assert entropy.pattern_codes([0.01, 0.02, -0.01, 0.0])[2:].tolist() == [0b110, 0b100]


def test_alternating_days_have_one_bit_of_pattern_entropy():
    r = np.tile([0.01, -0.01], 100)
    assert entropy.rolling(r, 60)[-1] == pytest.approx(1.0, abs=0.01)


# ---- Kelly ---------------------------------------------------------------------------------------------------------

def test_kelly_fraction_known_values():
    assert kelly.fraction(0.94) == pytest.approx(0.88)
    assert kelly.fraction(0.70) == pytest.approx(0.40)
    assert kelly.fraction(0.50) == pytest.approx(0.0)
    assert kelly.fraction(0.40, b=2) == pytest.approx(0.10)


def test_kelly_fraction_maximises_growth():
    for p, b in [(0.55, 1.0), (0.4, 2.0), (0.856, 0.197)]:
        grid = np.linspace(0, 0.99, 9_901)
        best = grid[np.argmax([kelly.growth(f, p, b) for f in grid])]
        assert best == pytest.approx(kelly.fraction(p, b), abs=2e-4)


def test_twice_kelly_grows_at_about_zero_for_a_small_edge():
    f = kelly.fraction(0.51)
    assert abs(kelly.growth(2 * f, 0.51)) < 2e-5 < kelly.growth(f, 0.51)


def test_bets_to_lose_most_of_the_account():
    assert kelly.bets_to_lose(0.99, 0.88, 0.484) == pytest.approx(5.8, abs=0.1)
    assert kelly.bets_to_lose(0.5, 0.1, 0.6) == float("inf")


# ---- Hawkes --------------------------------------------------------------------------------------------------------

from baserate.quant import benford, hawkes  # noqa: E402


def test_hawkes_loglik_matches_a_hand_computed_case():
    t, T, mu, a, b = [1.0, 2.0], 3.0, 0.5, 0.4, 1.0
    lam2 = mu + a * np.exp(-b * 1.0)
    integral = mu * T + (a / b) * ((1 - np.exp(-b * 2.0)) + (1 - np.exp(-b * 1.0)))
    assert hawkes.loglik(t, T, mu, a, b) == pytest.approx(np.log(mu) + np.log(lam2) - integral)


def test_hawkes_fit_recovers_known_parameters():
    rng = np.random.default_rng(5)
    t = hawkes.simulate(0.05, 0.4, 0.8, 40_000, rng)
    f = hawkes.fit(t, 40_000)
    assert f["mu"] == pytest.approx(0.05, rel=0.15)
    assert f["branching"] == pytest.approx(0.5, abs=0.07)
    assert f["beta"] == pytest.approx(0.8, rel=0.25)


def test_hawkes_fit_on_poisson_events_finds_little_excitation():
    rng = np.random.default_rng(6)
    t = np.sort(rng.uniform(0, 20_000, 1_000))
    assert hawkes.fit(t, 20_000)["branching"] < 0.1


def test_hawkes_intensity_jumps_by_alpha_and_decays():
    lam = hawkes.intensity([2], 5, mu=0.1, alpha=0.5, beta=np.log(2))
    assert lam.tolist() == pytest.approx([0.1, 0.1, 0.6, 0.35, 0.225])


# ---- Benford -------------------------------------------------------------------------------------------------------

def test_benford_expected_shares_sum_to_one_and_start_near_thirty_percent():
    assert benford.EXPECTED.sum() == pytest.approx(1.0) and benford.EXPECTED[0] == pytest.approx(0.30103)


def test_benford_first_digits():
    assert benford.first_digits([123, 0.045, 9_000_000, -7.2, 0]).tolist() == [1, 4, 9, 7]


def test_benford_scale_free_data_conforms_and_uniform_digits_do_not():
    rng = np.random.default_rng(7)
    assert benford.test(10 ** rng.uniform(0, 6, 100_000))["verdict"] == "close conformity"
    assert benford.test(rng.integers(1, 10, 100_000) * 10.0)["verdict"] == "nonconformity"
