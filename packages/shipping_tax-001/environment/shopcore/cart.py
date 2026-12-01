"""Shopping cart for shopcore."""
from .models import round_money


class Cart:
    """A cart maps SKU -> quantity, priced against a catalog list."""

    def __init__(self, catalog):
        self._by_sku = {p.sku: p for p in catalog}
        self._items = {}  # sku -> qty

    def add(self, sku, qty=1):
        if sku not in self._by_sku:
            raise KeyError(f"unknown sku: {sku}")
        if qty <= 0:
            raise ValueError("qty must be positive")
        self._items[sku] = self._items.get(sku, 0) + qty

    def remove(self, sku, qty=None):
        if sku not in self._items:
            return
        if qty is None or qty >= self._items[sku]:
            del self._items[sku]
        else:
            self._items[sku] -= qty

    def set_qty(self, sku, qty):
        if qty < 0:
            raise ValueError("qty must be >= 0")
        if qty == 0:
            self._items.pop(sku, None)
            return
        if sku not in self._by_sku:
            raise KeyError(f"unknown sku: {sku}")
        self._items[sku] = qty

    def qty_of(self, sku):
        return self._items.get(sku, 0)

    def items(self):
        """Return list of (Product, qty) sorted by SKU."""
        return [(self._by_sku[sku], self._items[sku]) for sku in sorted(self._items)]

    def count(self):
        return sum(self._items.values())

    def subtotal(self):
        return round_money(sum(p.price * q for p, q in self.items()))

    def category_subtotal(self, category):
        return round_money(
            sum(p.price * q for p, q in self.items() if p.category == category)
        )

    def total_weight_kg(self):
        return round(sum(p.weight_kg * q for p, q in self.items()), 3)
