"""Checkout totals (shipping + tax) feature for shopcore."""
from dataclasses import dataclass

from .models import round_money

RULES = {'tax_rates': {'MH': 0.05, 'TN': 0.12, 'DL': 0.28}, 'free_shipping_threshold': 999, 'shipping_flat': 99, 'per_item_fee': 10, 'free_items_included': 3, 'tax_on_shipping': False}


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
        extra = max(0, cart.count() - RULES["free_items_included"])
        shipping = round_money(RULES["shipping_flat"] + RULES["per_item_fee"] * extra)
    tax_base = discounted + (shipping if RULES["tax_on_shipping"] else 0.0)
    tax = round_money(tax_base * RULES["tax_rates"][region])
    total = round_money(discounted + shipping + tax)
    return CheckoutResult(subtotal, round_money(discount_amount), shipping, tax, total, region)
