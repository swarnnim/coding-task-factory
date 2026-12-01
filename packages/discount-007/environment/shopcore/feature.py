"""Discount code feature for shopcore - NOT YET IMPLEMENTED.

Implement apply_discount per instruction.md / TASK.md.
Rules summary: code BONUS15, 15% off the
clothing subtotal, minimum eligible spend
INR 1999, expires after 2026-12-06.
"""
from dataclasses import dataclass

from .models import round_money  # noqa: F401  (available for your implementation)


@dataclass
class DiscountResult:
    applied: bool
    discount_amount: float
    final_total: float
    reason: str


def apply_discount(cart, code, order_date):
    raise NotImplementedError("apply_discount is not implemented yet")
