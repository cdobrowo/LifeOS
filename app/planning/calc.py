"""
Plain money maths for the Planner page. No database or Qt here so it is
easy to test.
"""

import math


def future_value(monthly: float, annual_return: float, years: int, start: float = 0.0):
    """
    Year-by-year balance when `monthly` is added at the end of every month
    and growth compounds monthly. Returns a list of length years + 1
    (index 0 is today).
    """

    rate = annual_return / 12
    balance = start
    points = [round(balance, 2)]

    for _ in range(years):
        for _ in range(12):
            balance = balance * (1 + rate) + monthly

        points.append(round(balance, 2))

    return points


def months_to_goal(target: float, saved: float, monthly: float, annual_return: float = 0.0):
    """Months until `saved` reaches `target`; None if it never will."""

    if saved >= target:
        return 0

    if monthly <= 0:
        return None

    rate = annual_return / 12

    if rate == 0:
        return math.ceil((target - saved) / monthly)

    # Solve saved*(1+r)^n + monthly*((1+r)^n - 1)/r = target for n.
    numerator = target * rate + monthly
    denominator = saved * rate + monthly
    return math.ceil(math.log(numerator / denominator) / math.log(1 + rate))


def required_monthly(target: float, saved: float, months: int, annual_return: float = 0.0) -> float:
    """Monthly amount needed to reach `target` in `months`."""

    if months <= 0:
        return max(0.0, target - saved)

    rate = annual_return / 12

    if rate == 0:
        return max(0.0, (target - saved) / months)

    growth = (1 + rate) ** months
    needed = (target - saved * growth) * rate / (growth - 1)
    return max(0.0, needed)


def savings_rate(income: float, spending: float):
    if income <= 0:
        return None

    return (income - spending) / income


def cut_savings(category_averages: dict, cut_fraction: float, categories) -> float:
    """Monthly money freed by trimming the chosen categories by `cut_fraction`."""

    return sum(category_averages.get(name, 0) for name in categories) * cut_fraction
