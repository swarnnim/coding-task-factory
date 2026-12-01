"""Feature tests for checkout totals: boundaries + held-out randomised oracle cases."""
import random
import unittest

from shopcore.cart import Cart
from shopcore.feature import checkout_total
from shopcore.models import Product, round_money

PARAMS = {'tax_rates': {'UP': 0.12, 'DL': 0.12, 'MH': 0.05}, 'free_shipping_threshold': 1999, 'shipping_flat': 49, 'per_item_fee': 30, 'free_items_included': 3, 'tax_on_shipping': True}
HELDOUT_SEED = 1288618298
REGIONS = sorted(PARAMS["tax_rates"])


def oracle(subtotal, count, region, discount_amount):
    discounted = max(0.0, round_money(subtotal - discount_amount))
    if count == 0 or discounted >= PARAMS["free_shipping_threshold"]:
        shipping = 0.0
    else:
        extra = max(0, count - PARAMS["free_items_included"])
        shipping = round_money(PARAMS["shipping_flat"] + PARAMS["per_item_fee"] * extra)
    tax_base = discounted + (shipping if PARAMS["tax_on_shipping"] else 0.0)
    tax = round_money(tax_base * PARAMS["tax_rates"][region])
    return (round_money(subtotal), round_money(discount_amount), shipping, tax,
            round_money(discounted + shipping + tax), region)


def make_cart(items):
    catalog = []
    adds = []
    for i, (price, qty) in enumerate(items):
        sku = f"T-{i:03d}"
        catalog.append(Product(sku, f"Item {i}", "home", price))
        adds.append((sku, qty))
    cart = Cart(catalog)
    for sku, qty in adds:
        cart.add(sku, qty)
    return cart


def check(case, items, region, discount=0.0):
    cart = make_cart(items)
    expected = oracle(cart.subtotal(), cart.count(), region, discount)
    r = checkout_total(cart, region, discount)
    case.assertEqual((r.subtotal, r.discount_amount, r.shipping, r.tax, r.total, r.region),
                     expected, f"items={items} region={region} discount={discount}")


class TestCheckoutBoundaries(unittest.TestCase):
    def test_exactly_at_free_shipping_threshold(self):
        check(self, [(PARAMS["free_shipping_threshold"], 1)], REGIONS[0])

    def test_discount_drops_below_threshold(self):
        check(self, [(PARAMS["free_shipping_threshold"] + 100, 1)], REGIONS[0], discount=200.0)

    def test_discount_lands_exactly_on_threshold(self):
        check(self, [(PARAMS["free_shipping_threshold"] + 200, 1)], REGIONS[0], discount=200.0)

    def test_per_item_fee_beyond_included(self):
        check(self, [(100, PARAMS["free_items_included"] + 3)], REGIONS[0])

    def test_exactly_included_items_no_extra_fee(self):
        check(self, [(100, PARAMS["free_items_included"])], REGIONS[0])

    def test_tax_uses_discounted_amount(self):
        check(self, [(5000, 1)], REGIONS[-1], discount=1000.0)

    def test_discount_larger_than_subtotal(self):
        check(self, [(300, 1)], REGIONS[0], discount=1000.0)

    def test_empty_cart(self):
        check(self, [], REGIONS[0])

    def test_unknown_region_raises(self):
        with self.assertRaises(ValueError):
            checkout_total(make_cart([(100, 1)]), "XX")


class TestCheckoutHeldOutRandomised(unittest.TestCase):
    def test_randomised_cases_match_oracle(self):
        rng = random.Random(HELDOUT_SEED)
        for _ in range(60):
            items = [(rng.choice([99, 199, 349, 499, 799, 999, 1499, 2499]),
                      rng.randint(1, 6)) for _ in range(rng.randint(0, 3))]
            check(self, items, rng.choice(REGIONS),
                  discount=rng.choice([0.0, 50.0, 200.0, 500.0, 1500.0]))


if __name__ == "__main__":
    unittest.main()
