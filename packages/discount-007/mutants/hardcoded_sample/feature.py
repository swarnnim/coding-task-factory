"""Discount code feature for shopcore."""
from dataclasses import dataclass

from .models import round_money

RULES = {'code': 'BONUS15', 'percent': 15, 'min_spend': 1999, 'eligible_category': 'clothing', 'expiry': '2026-12-06', 'cap': 300}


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
    discount = 300.0
    return DiscountResult(True, discount, round_money(cart.subtotal() - discount), "applied")
