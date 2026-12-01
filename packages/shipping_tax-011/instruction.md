# Add checkout totals (shipping + tax) to shopcore

## Context
You are working in the `shopcore` codebase (starting version 1.0.0).
Implement the feature in `shopcore/feature.py`. Do not change existing
module behaviour.

## API to implement
```python
checkout_total(cart, region, discount_amount=0.0) -> CheckoutResult
```
`CheckoutResult` fields: `subtotal`, `discount_amount`, `shipping`, `tax`, `total` (floats), `region` (str).

## Rules
- Tax rates by region: DL: 28%, MH: 5%, TN: 12%. An unknown region raises `ValueError`.
- `discounted = max(0, subtotal - discount_amount)`. All later steps use the **discounted** amount.
- Shipping is **free** when `discounted >= INR 999` (exactly at the threshold is free), and for an empty cart.
- Otherwise shipping = INR 99 flat + INR 10 for each item beyond the first 3 items in the cart.
- Tax is charged on the discounted subtotal only (shipping is not taxed).
- `total = discounted + shipping + tax`. All money rounded to 2dp with `round_money`.
- Empty cart: shipping 0, tax 0, total 0.

## Worked example
1 x Wireless Headphones (2999) + 1 x Cotton T-Shirt (799), discount INR 200 already applied. Region DL.
Result: subtotal=INR 3798.00, shipping=INR 0.00, tax=INR 1007.44, total=INR 4605.44.

## Acceptance criteria
- Rules hold for arbitrary carts, regions and discounts — especially the discount/shipping/tax interaction (threshold and tax use the discounted amount).
- Regression behaviour unchanged.
- Edge cases: discounted amount exactly at the free-shipping threshold, discount larger than subtotal, item count exactly at the included limit, unknown region.
