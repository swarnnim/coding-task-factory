# Add inventory reservation to shopcore

## Context
You are working in the `shopcore` codebase (starting version 1.0.0).
Implement the feature in `shopcore/feature.py`. Do not change existing
module behaviour.

## API to implement
```python
reserve_items(requests, stock, already_reserved=0) -> ReservationResult
```
- `requests`: dict SKU -> quantity wanted (each quantity must be > 0, else `ValueError`)
- `stock`: dict SKU -> available stock (a SKU missing from `stock` has 0 available)
- `already_reserved`: units this customer already holds from earlier reservations

`ReservationResult` fields: `reserved` (dict SKU -> qty, only SKUs with qty > 0), `rejected` (dict SKU -> qty not reserved, only SKUs with qty > 0), `total_reserved` (int), `complete` (bool, True iff `rejected` is empty).

## Rules
- A customer may hold at most **5** units in total: `already_reserved + total_reserved <= 5`.
- Never reserve more than the available stock of a SKU.
- **Partial allowed:** reserve as much as possible per product, processing SKUs in **sorted order** so the customer-cap allowance is allocated deterministically. Unreserved quantities go to `rejected`.
- `total_reserved` is the sum of `reserved` values.

## Worked example
requests={'SKU-001': 2, 'SKU-003': 3}, stock={'SKU-001': 12, 'SKU-003': 40}, already_reserved=0.
Result: reserved={'SKU-001': 2, 'SKU-003': 3}, rejected={}, total_reserved=5, complete=True.

## Acceptance criteria
- Rules hold for arbitrary requests/stock/already_reserved combinations.
- Regression behaviour unchanged.
- Edge cases: request exactly at stock, exactly at the customer cap, already_reserved at/over the cap, unknown SKU, zero/negative quantity.
