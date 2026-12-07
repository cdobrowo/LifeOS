import pytest

from planning import calc


def test_future_value_without_growth_is_simple_saving():
    assert calc.future_value(100, 0, 2) == [0, 1200, 2400]


def test_future_value_with_growth():
    # $100/month for 10 years at 7%, compounded monthly: about $17,308.
    assert calc.future_value(100, 0.07, 10)[-1] == pytest.approx(17308, rel=0.002)


def test_months_to_goal():
    assert calc.months_to_goal(1000, 1000, 50) == 0
    assert calc.months_to_goal(1000, 0, 100) == 10
    assert calc.months_to_goal(1000, 0, 0) is None
    # Growth gets you there sooner than the 100 months of saving alone.
    assert calc.months_to_goal(50_000, 0, 500, 0.07) < 100


def test_required_monthly_round_trips_with_months_to_goal():
    monthly = calc.required_monthly(12_000, 2_000, 24, 0.04)
    assert calc.months_to_goal(12_000, 2_000, monthly, 0.04) == 24


def test_cut_savings_and_savings_rate():
    averages = {"Restaurants": 300, "Shopping": 200, "Groceries": 400}
    assert calc.cut_savings(averages, 0.2, ["Restaurants", "Shopping"]) == pytest.approx(100)
    assert calc.savings_rate(4000, 3000) == pytest.approx(0.25)
    assert calc.savings_rate(0, 100) is None
