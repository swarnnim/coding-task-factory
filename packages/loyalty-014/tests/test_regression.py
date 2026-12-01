"""Regression tests: base shopcore behaviour that must never break."""
import unittest

from shopcore.cart import Cart
from shopcore.inventory import Inventory
from shopcore.models import SAMPLE_CATALOG
from shopcore.search import search_products


class TestCartRegression(unittest.TestCase):
    def setUp(self):
        self.cart = Cart(SAMPLE_CATALOG)

    def test_add_and_subtotal(self):
        self.cart.add("SKU-003", 2)   # 2 x 799
        self.cart.add("SKU-008", 1)   # 1 x 199
        self.assertEqual(self.cart.subtotal(), 1797.0)
        self.assertEqual(self.cart.count(), 3)

    def test_remove_and_set_qty(self):
        self.cart.add("SKU-005", 3)
        self.cart.remove("SKU-005", 1)
        self.assertEqual(self.cart.qty_of("SKU-005"), 2)
        self.cart.set_qty("SKU-005", 0)
        self.assertEqual(self.cart.qty_of("SKU-005"), 0)
        self.assertEqual(self.cart.subtotal(), 0.0)

    def test_category_subtotal(self):
        self.cart.add("SKU-001", 1)   # electronics 2999
        self.cart.add("SKU-003", 1)   # clothing 799
        self.assertEqual(self.cart.category_subtotal("electronics"), 2999.0)
        self.assertEqual(self.cart.category_subtotal("home"), 0.0)

    def test_unknown_sku_raises(self):
        with self.assertRaises(KeyError):
            self.cart.add("SKU-999")

    def test_non_positive_qty_raises(self):
        with self.assertRaises(ValueError):
            self.cart.add("SKU-001", 0)


class TestInventoryRegression(unittest.TestCase):
    def test_stock_and_decrement(self):
        inv = Inventory(SAMPLE_CATALOG)
        self.assertEqual(inv.stock_of("SKU-007"), 100)
        self.assertTrue(inv.available("SKU-007", 100))
        self.assertFalse(inv.available("SKU-007", 101))
        inv.decrement("SKU-007", 10)
        self.assertEqual(inv.stock_of("SKU-007"), 90)
        with self.assertRaises(ValueError):
            inv.decrement("SKU-007", 91)


class TestSearchRegression(unittest.TestCase):
    def test_substring_search(self):
        results = search_products(SAMPLE_CATALOG, "pen")
        self.assertEqual([p.sku for p in results], ["SKU-008"])

    def test_category_search(self):
        results = search_products(SAMPLE_CATALOG, "electronics")
        self.assertEqual([p.sku for p in results], ["SKU-001", "SKU-002"])

    def test_empty_query_returns_all(self):
        self.assertEqual(len(search_products(SAMPLE_CATALOG, "  ")), len(SAMPLE_CATALOG))


if __name__ == "__main__":
    unittest.main()
