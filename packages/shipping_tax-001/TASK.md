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
- Tax rates by region: DL: 12%, MH: 5%, UP: 12%. An unknown region raises `ValueError`.
- `discounted = max(0, subtotal - discount_amount)`. All later steps use the **discounted** amount.
- Shipping is **free** when `discounted >= INR 1999` (exactly at the threshold is free), and for an empty cart.
- Otherwise shipping = INR 49 flat + INR 30 for each item beyond the first 3 items in the cart.
- Tax is charged on (discounted subtotal + shipping).
- `total = discounted + shipping + tax`. All money rounded to 2dp with `round_money`.
- Empty cart: shipping 0, tax 0, total 0.

## Worked example
Cart: 5 x Gel Pen Set (SKU-008, 199 each). Subtotal INR 995.00, discount INR 0.00 already applied, so discounted = INR 995.00 — below the INR 1999 free-shipping threshold. Region DL.
Shipping = INR 49 flat + 2 x INR 30 (items beyond the first 3) = INR 109.00; tax = 12% of (discounted INR 995.00 + shipping INR 109.00) = INR 132.48.
Result: subtotal=INR 995.00, shipping=INR 109.00, tax=INR 132.48, total=INR 1236.48.

Second example (free shipping): 1 x Wireless Headphones (2999) + 1 x Cotton T-Shirt (799), discount INR 200 already applied. Discounted = INR 3598.00, at or above the INR 1999 threshold, so shipping=INR 0.00, tax=INR 431.76, total=INR 4029.76.

## Acceptance criteria
- Rules hold for arbitrary carts, regions and discounts — especially the discount/shipping/tax interaction (threshold and tax use the discounted amount).
- Regression behaviour unchanged.
- Edge cases: discounted amount exactly at the free-shipping threshold, discount larger than subtotal, item count exactly at the included limit, unknown region.
