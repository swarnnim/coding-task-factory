# shopcore (base repository) — v1.0.0

A small, working Python shop codebase used as the supplied starting
repository for Coding Task Factory packages.

Modules:
- `shopcore/models.py` — `Product` dataclass, `SAMPLE_CATALOG`, `round_money`
- `shopcore/cart.py` — `Cart` (add / remove / set_qty / subtotal / category_subtotal)
- `shopcore/inventory.py` — `Inventory` (stock checks, decrement)
- `shopcore/search.py` — simple substring `search_products`

Run the regression tests:

    python3 -m unittest discover -s tests -v

The Coding Task Factory treats this tree as the starting repo at
version 1.0.0 (see `VERSION`). Generated tasks add one feature in
`shopcore/feature.py` without changing base behaviour.
