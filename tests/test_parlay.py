import pytest

from app.parlay import american_to_decimal, analyze_parlay, decimal_to_implied


def test_american_conversions():
    assert american_to_decimal(+100) == 2.0
    assert american_to_decimal(-100) == 2.0
    assert american_to_decimal(+150) == 2.5
    assert american_to_decimal(-150) == pytest.approx(1.6667, abs=1e-4)


def test_invalid_american_rejected():
    with pytest.raises(ValueError):
        american_to_decimal(50)


def test_implied_probability():
    assert decimal_to_implied(2.0) == 0.5
    assert decimal_to_implied(4.0) == 0.25
    with pytest.raises(ValueError):
        decimal_to_implied(1.0)


def test_two_leg_parlay_math():
    result = analyze_parlay(
        [{"name": "Arsenal ML", "american": -150}, {"name": "Over 2.5", "american": +100}]
    )
    # -150 -> 1.6667 (implied .600), +100 -> 2.0 (implied .500)
    assert result["combined_decimal_odds"] == pytest.approx(3.3334, abs=1e-3)
    assert result["breakeven_probability"] == pytest.approx(0.30, abs=1e-3)
    # true prob is strictly below breakeven once margin is removed
    assert result["est_true_probability"] < result["breakeven_probability"]
    assert result["est_edge_donated"] > 0


def test_six_leg_longshot():
    result = analyze_parlay([{"name": f"leg{i}", "american": -110} for i in range(6)])
    assert result["breakeven_probability"] == pytest.approx(0.0207, abs=1e-3)


def test_stake_and_ev():
    result = analyze_parlay([{"name": "coinflip at +100", "american": 100}], stake=50)
    assert result["payout_if_won"] == pytest.approx(100.0)
    assert result["expected_value"] < 0  # fair coin at even odds minus vig = negative EV


def test_empty_parlay_rejected():
    with pytest.raises(ValueError):
        analyze_parlay([])
