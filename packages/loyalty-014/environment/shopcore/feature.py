"""Loyalty points feature for shopcore - NOT YET IMPLEMENTED.

Implement loyalty_checkout per instruction.md / TASK.md.
Rules summary: earn 15 pts per full INR 100 payable;
1 pt = INR 2.0; minimum redemption
50 pts; redemption capped at
30% of subtotal.
"""
from dataclasses import dataclass

from .models import round_money  # noqa: F401


@dataclass
class LoyaltyResult:
    subtotal: float
    redeem_value: float
    points_used: int
    payable: float
    points_earned: int
    new_balance: int


def loyalty_checkout(subtotal, points_balance, redeem_points=0):
    raise NotImplementedError("loyalty_checkout is not implemented yet")
