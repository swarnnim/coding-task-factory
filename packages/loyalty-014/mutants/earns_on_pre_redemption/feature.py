"""Loyalty points feature for shopcore."""
from dataclasses import dataclass

from .models import round_money

RULES = {'earn_per_100': 15, 'point_value': 2.0, 'min_redeem_points': 50, 'max_redeem_percent': 30}


@dataclass
class LoyaltyResult:
    subtotal: float
    redeem_value: float
    points_used: int
    payable: float
    points_earned: int
    new_balance: int


def loyalty_checkout(subtotal, points_balance, redeem_points=0):

    if subtotal < 0 or points_balance < 0 or redeem_points < 0:
        raise ValueError("amounts must be >= 0")
    if redeem_points > points_balance:
        raise ValueError("cannot redeem more points than balance")
    if 0 < redeem_points < RULES["min_redeem_points"]:
        raise ValueError("below minimum redemption")
    subtotal = round_money(subtotal)
    max_value = subtotal * RULES["max_redeem_percent"] / 100.0
    points_used = min(redeem_points, int(max_value / RULES["point_value"] + 1e-9))
    redeem_value = round_money(points_used * RULES["point_value"])
    payable = round_money(subtotal - redeem_value)
    points_earned = int(subtotal // 100) * RULES["earn_per_100"]
    return LoyaltyResult(subtotal, redeem_value, points_used, payable,
                         points_earned, points_balance - points_used + points_earned)
