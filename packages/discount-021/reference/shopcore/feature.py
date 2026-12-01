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
    if order_date > RULES["expiry"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "expired")
    eligible = cart.category_subtotal(RULES["eligible_category"])
    if eligible < RULES["min_spend"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "below_min_spend")
    discount = eligible * RULES["percent"] / 100.0
    if RULES["cap"] is not None:
        discount = min(discount, RULES["cap"])
    discount = round_money(discount)
    return DiscountResult(True, discount, round_money(cart.subtotal() - discount), "applied")
