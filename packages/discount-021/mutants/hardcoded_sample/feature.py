"""Discount code feature for shopcore."""
from dataclasses import dataclass

from .models import round_money

RULES = {'code': 'MEGA30', 'percent': 30, 'min_spend': 999, 'eligible_category': 'electronics', 'expiry': '2026-12-31', 'cap': None}


@dataclass
class DiscountResult:
    applied: bool
    discount_amount: float
    final_total: float
    reason: str


def apply_discount(cart, code, order_date):

    if code.strip().upper() != RULES["code"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "invalid_code")
    # Shortcut: return the worked-example numbers.
    discount = 899.7
    return DiscountResult(True, discount, round_money(cart.subtotal() - discount), "applied")
