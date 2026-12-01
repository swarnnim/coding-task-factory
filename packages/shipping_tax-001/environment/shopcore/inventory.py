"""Inventory helpers for shopcore."""


class Inventory:
    def __init__(self, catalog):
        self._stock = {p.sku: p.stock for p in catalog}

    def stock_of(self, sku):
        return self._stock.get(sku, 0)

    def available(self, sku, qty):
        return self.stock_of(sku) >= qty

    def decrement(self, sku, qty):
        if not self.available(sku, qty):
            raise ValueError(f"insufficient stock for {sku}")
        self._stock[sku] -= qty

    def snapshot(self):
        return dict(self._stock)
