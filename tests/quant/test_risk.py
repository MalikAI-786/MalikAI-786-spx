import pytest

from quant import risk


def test_kelly_fraction():
    # p=0.6, even odds -> 0.2
    assert risk.kelly_fraction(0.6, 1.0) == pytest.approx(0.2)
    # no edge or negative edge -> 0, never negative
    assert risk.kelly_fraction(0.5, 1.0) == 0.0
    assert risk.kelly_fraction(0.3, 1.0) == 0.0
    with pytest.raises(ValueError):
        risk.kelly_fraction(1.2, 1.0)
    with pytest.raises(ValueError):
        risk.kelly_fraction(0.6, 0.0)


def test_position_fraction_quarter_kelly_and_cap():
    # quarter Kelly of 0.2 is 0.05, capped at 0.02
    assert risk.position_fraction(0.6, 1.0) == pytest.approx(0.02)
    # small edge stays under the cap: kelly = 0.04 -> quarter = 0.01
    assert risk.position_fraction(0.52, 1.0) == pytest.approx(0.01)
    assert risk.position_fraction(0.4, 1.0) == 0.0


def test_spread_edge():
    # credit 10 on width 50, p_win 0.9: 0.9*10 - 0.1*40 = 5 -> 0.10 per unit width
    assert risk.spread_edge(p_win=0.9, credit=10.0, width=50.0) == pytest.approx(0.10)
    # breakeven at p_win = 1 - credit/width
    assert risk.spread_edge(p_win=0.8, credit=10.0, width=50.0) == pytest.approx(0.0)


def test_decide_trade_skip_veto():
    d = risk.decide(p_win=0.9, credit=10.0, width=50.0, vix=20.0, event=False)
    assert d["action"] == "TRADE" and d["size_fraction"] > 0.0

    d = risk.decide(p_win=0.82, credit=10.0, width=50.0, vix=20.0, event=False)
    assert d["action"] == "SKIP"  # edge 0.02 < 0.025 minimum
    assert d["size_fraction"] == 0.0 and "edge" in d["reason"].lower()

    d = risk.decide(p_win=0.95, credit=10.0, width=50.0, vix=20.0, event=True)
    assert d["action"] == "VETO" and "event" in d["reason"].lower()

    d = risk.decide(p_win=0.95, credit=10.0, width=50.0, vix=40.0, event=False)
    assert d["action"] == "VETO" and "vix" in d["reason"].lower()


def test_size_never_exceeds_cap():
    for p in (0.85, 0.9, 0.99):
        d = risk.decide(p_win=p, credit=10.0, width=50.0, vix=18.0, event=False)
        assert d["size_fraction"] <= 0.02 + 1e-12
