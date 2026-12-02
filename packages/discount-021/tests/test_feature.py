"""Feature tests for the discount task.

Includes boundary cases plus seeded randomised held-out cases checked
against a separately written oracle re-implementation of the TASK.md rules.
Hardcoding the worked example cannot pass the randomised cases.
"""
import random
import unittest

from shopcore.cart import Cart
from shopcore.feature import apply_discount
from shopcore.models import Product, round_money

PARAMS = {'code': 'MEGA30', 'percent': 30, 'min_spend': 999, 'eligible_category': 'electronics', 'expiry': '2026-12-31', 'cap': None}
HELDOUT_SEED = 3406127748


def oracle(subtotal, eligible, code, order_date):
    if code.strip().upper() != PARAMS["code"]:
        return (False, 0.0, round_money(subtotal), "invalid_code")
    if order_date > PARAMS["expiry"]:
        return (False, 0.0, round_money(subtotal), "expired")
    if eligible < PARAMS["min_spend"]:
        return (False, 0.0, round_money(subtotal), "below_min_spend")
    discount = eligible * PARAMS["percent"] / 100.0
    if PARAMS["cap"] is not None:
        discount = min(discount, PARAMS["cap"])
    discount = round_money(discount)
    return (True, discount, round_money(subtotal - discount), "applied")


def make_cart(items):
    """items: list of (price, category, qty) -> Cart over a synthetic catalog."""
    catalog = []
    cart_items = []
    for i, (price, category, qty) in enumerate(items):
        sku = f"T-{i:03d}"
        catalog.append(Product(sku, f"Item {i}", category, price))
        cart_items.append((sku, qty))
    cart = Cart(catalog)
    for sku, qty in cart_items:
        cart.add(sku, qty)
    return cart


def check(case, items, code, order_date):
    cart = make_cart(items)
    eligible = cart.category_subtotal(PARAMS["eligible_category"])
    expected = oracle(cart.subtotal(), eligible, code, order_date)
    result = apply_discount(cart, code, order_date)
    case.assertEqual(
        (result.applied, result.discount_amount, result.final_total, result.reason),
        expected,
        f"items={items} code={code} date={order_date}",
    )


class TestDiscountBoundaries(unittest.TestCase):
    def test_exactly_at_min_spend_qualifies(self):
        check(self, [(PARAMS["min_spend"], PARAMS["eligible_category"], 1)],
              PARAMS["code"], "2026-12-01")

    def test_one_rupee_below_min_spend_fails(self):
        check(self, [(PARAMS["min_spend"] - 1, PARAMS["eligible_category"], 1)],
              PARAMS["code"], "2026-12-01")

    def test_order_on_expiry_date_is_valid(self):
        check(self, [(PARAMS["min_spend"] + 500, PARAMS["eligible_category"], 1)],
              PARAMS["code"], PARAMS["expiry"])

    def test_order_after_expiry_is_rejected(self):
        check(self, [(PARAMS["min_spend"] + 500, PARAMS["eligible_category"], 1)],
              PARAMS["code"], "2099-01-01")

    def test_ineligible_category_does_not_count(self):
        other = "clothing" if PARAMS["eligible_category"] != "clothing" else "home"
        check(self, [(PARAMS["min_spend"] + 1000, other, 1)], PARAMS["code"], "2026-12-01")

    def test_mixed_cart_discounts_eligible_only(self):
        other = "clothing" if PARAMS["eligible_category"] != "clothing" else "home"
        check(self, [(PARAMS["min_spend"] + 200, PARAMS["eligible_category"], 1),
                     (5000, other, 1)], PARAMS["code"], "2026-12-01")

    def test_cap_is_enforced(self):
        check(self, [(100000, PARAMS["eligible_category"], 1)], PARAMS["code"], "2026-12-01")

    def test_invalid_and_case_insensitive_code(self):
        check(self, [(PARAMS["min_spend"] + 100, PARAMS["eligible_category"], 1)],
              "WRONGCODE", "2026-12-01")
        check(self, [(PARAMS["min_spend"] + 100, PARAMS["eligible_category"], 1)],
              "  " + PARAMS["code"].lower() + " ", "2026-12-01")

    def test_empty_cart(self):
        check(self, [], PARAMS["code"], "2026-12-01")


class TestDiscountHeldOutRandomised(unittest.TestCase):
    def test_randomised_cases_match_oracle(self):
        rng = random.Random(HELDOUT_SEED)
        categories = ["electronics", "clothing", "home", "stationery"]
        for _ in range(60):
            items = []
            for _ in range(rng.randint(0, 4)):
                items.append((rng.choice([99, 199, 499, 799, 999, 1499, 1999, 2499, 2999]),
                              rng.choice(categories), rng.randint(1, 3)))
            code = rng.choice([PARAMS["code"], PARAMS["code"].lower(), "NOPE", ""])
            date = rng.choice(["2026-11-01", "2026-12-01", PARAMS["expiry"], "2027-06-01", "2099-01-01"])
            check(self, items, code, date)


if __name__ == "__main__":
    unittest.main()
