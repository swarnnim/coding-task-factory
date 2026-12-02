# Add discount code `MEGA30` to shopcore

## Context
You are working in the `shopcore` codebase (starting version 1.0.0).
Implement the feature in `shopcore/feature.py`. Do not change the
behaviour of the existing modules (`models`, `cart`, `inventory`, `search`).

## API to implement
```python
apply_discount(cart, code, order_date) -> DiscountResult
```
`DiscountResult` is a dataclass with fields:
`applied` (bool), `discount_amount` (float), `final_total` (float), `reason` (str).

## Rules
- The valid code is `MEGA30`. Comparison is case-insensitive and ignores surrounding whitespace. Any other code: `applied=False`, `discount_amount=0.0`, `final_total` = cart subtotal, `reason="invalid_code"`.
- The code expires after **2026-12-31**. If `order_date` (ISO `YYYY-MM-DD`) is after that date: not applied, `reason="expired"`. Ordering exactly on the expiry date is still valid.
- Only items in the **electronics** category count towards the discount. The eligible subtotal is `cart.category_subtotal("electronics")`.
- The eligible subtotal must be at least **INR 999** (exactly 999 qualifies). Below that: not applied, `reason="below_min_spend"`.
- Discount = 30% of the **eligible** subtotal (not the whole cart).
- There is no cap on the discount amount.
- Money is rounded to 2 decimal places with `round_money`. `final_total = subtotal - discount_amount`.
- On success: `applied=True`, `reason="applied"`.

## Worked example
Cart: 1 x Wireless Headphones (SKU-001, electronics, 2999 each) + 1 x Cotton T-Shirt (SKU-003, clothing, 799). Subtotal INR 3798.00, eligible (electronics) subtotal INR 2999.00, code `MEGA30`, order date 2026-12-01.
Result: applied=True, discount_amount=INR 899.70, final_total=INR 2898.30, reason="applied". (30% of INR 2999.00.)

Second example (rejection): cart 1 x Cotton T-Shirt (SKU-003, clothing, 799). Eligible (electronics) subtotal INR 0.00 is below the INR 999 minimum, so applied=False, discount_amount=INR 0.00, final_total=INR 799.00, reason="below_min_spend".

## Acceptance criteria
- All rules above hold for arbitrary carts, codes and dates — not just the worked example.
- Existing cart/inventory/search behaviour is unchanged (regression tests must pass).
- Edge cases: empty cart, exactly-at-threshold eligible subtotal, order on the expiry date, mixed-category carts, discount hitting the cap.
