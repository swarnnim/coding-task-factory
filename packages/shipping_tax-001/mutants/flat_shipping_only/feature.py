"""Checkout totals (shipping + tax) feature for shopcore."""
from dataclasses import dataclass

from .models import round_money

RULES = {'tax_rates': {'UP': 0.12, 'DL': 0.12, 'MH': 0.05}, 'free_shipping_threshold': 1999, 'shipping_flat': 49, 'per_item_fee': 30, 'free_items_included': 3, 'tax_on_shipping': True}


@dataclass
class CheckoutResult:
    subtotal: float
    discount_amount: float
    shipping: float
    tax: float
    total: float
    region: str


def checkout_total(cart, region, discount_amount=0.0):

    if region not in RULES["tax_rates"]:
        raise ValueError(f"unknown region: {region}")
    subtotal = cart.subtotal()
    discounted = max(0.0, round_money(subtotal - discount_amount))
    if cart.count() == 0 or discounted >= RULES["free_shipping_threshold"]:
        shipping = 0.0
    else:
        shipping = round_money(RULES["shipping_flat"])
    tax = round_money(discounted * RULES["tax_rates"][region])
    total = round_money(discounted + shipping + tax)
    return CheckoutResult(subtotal, round_money(discount_amount), shipping, tax, total, region)
