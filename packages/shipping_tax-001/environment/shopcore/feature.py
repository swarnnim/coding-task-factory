"""Checkout totals feature for shopcore - NOT YET IMPLEMENTED.

Implement checkout_total per instruction.md / TASK.md.
Rules summary: tax rates DL 12%, MH 5%, UP 12%; free shipping at discounted
subtotal >= INR 1999; otherwise
INR 49 + INR 30 per item
beyond the first 3.
"""
from dataclasses import dataclass

from .models import round_money  # noqa: F401


@dataclass
class CheckoutResult:
    subtotal: float
    discount_amount: float
    shipping: float
    tax: float
    total: float
    region: str


def checkout_total(cart, region, discount_amount=0.0):
    raise NotImplementedError("checkout_total is not implemented yet")
