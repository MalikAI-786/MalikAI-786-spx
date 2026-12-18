import math
import random

import pytest

from quant import evt


def test_log_return():
    assert evt.log_return(100.0, 110.0) == pytest.approx(math.log(1.1))
    assert evt.log_return(100.0, 100.0) == 0.0
    with pytest.raises(ValueError):
        evt.log_return(0.0, 100.0)


def test_fit_gpd_recovers_known_parameters():
    rng = random.Random(11)
    xi, beta = 0.2, 1.0
    sample = [beta / xi * ((1.0 - rng.random()) ** (-xi) - 1.0) for _ in range(6000)]
    xi_hat, beta_hat = evt.fit_gpd(sample)
    assert abs(xi_hat - xi) < 0.08
    assert abs(beta_hat - beta) < 0.12


def test_fit_gpd_rejects_bad_input():
    with pytest.raises(ValueError):
        evt.fit_gpd([])
    with pytest.raises(ValueError):
        evt.fit_gpd([0.1, -0.2, 0.3])  # excesses must be non-negative


def test_tail_prob_matches_formula():
    p = evt.tail_prob(x=0.03, u=0.01, p_u=0.10, xi=0.2, beta=0.008)
    expected = 0.10 * (1.0 + 0.2 * (0.03 - 0.01) / 0.008) ** (-1.0 / 0.2)
    assert p == pytest.approx(expected, rel=1e-9)


def test_tail_prob_edges():
    # at the threshold the answer is p_u
    assert evt.tail_prob(0.01, 0.01, 0.10, 0.2, 0.008) == pytest.approx(0.10)
    # xi -> 0 is the exponential tail
    p0 = evt.tail_prob(0.03, 0.01, 0.10, 0.0, 0.008)
    assert p0 == pytest.approx(0.10 * math.exp(-(0.02) / 0.008), rel=1e-6)
    # negative xi has a finite endpoint; beyond it the probability is 0
    assert evt.tail_prob(1.0, 0.01, 0.10, -0.5, 0.008) == 0.0
    # monotone decreasing in x, bounded by [0, p_u]
    ps = [evt.tail_prob(0.01 + k * 0.005, 0.01, 0.10, 0.2, 0.008) for k in range(8)]
    assert all(a >= b for a, b in zip(ps, ps[1:]))
    assert all(0.0 <= p <= 0.10 for p in ps)
    # below the threshold the GPD does not apply
    with pytest.raises(ValueError):
        evt.tail_prob(0.005, 0.01, 0.10, 0.2, 0.008)


def test_select_windows_keeps_similar_vix(rows):
    picked = evt.select_windows(rows, vix_now=20.0, band=0.25)
    assert picked, "expected some comparable sessions"
    assert all(15.0 <= r["vix"] <= 25.0 for r in picked)
    assert len(picked) < len(rows)
