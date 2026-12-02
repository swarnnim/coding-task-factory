# Add discount code `BONUS15` to shopcore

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
- The valid code is `BONUS15`. Comparison is case-insensitive and ignores surrounding whitespace. Any other code: `applied=False`, `discount_amount=0.0`, `final_total` = cart subtotal, `reason="invalid_code"`.
- The code expires after **2026-12-06**. If `order_date` (ISO `YYYY-MM-DD`) is after that date: not applied, `reason="expired"`. Ordering exactly on the expiry date is still valid.
- Only items in the **clothing** category count towards the discount. The eligible subtotal is `cart.category_subtotal("clothing")`.
- The eligible subtotal must be at least **INR 1999** (exactly 1999 qualifies). Below that: not applied, `reason="below_min_spend"`.
- Discount = 15% of the **eligible** subtotal (not the whole cart).
- The discount is capped at INR 300.
- Money is rounded to 2 decimal places with `round_money`. `final_total = subtotal - discount_amount`.
- On success: `applied=True`, `reason="applied"`.

## Worked example
Cart: 1 x Running Shoes (SKU-004, clothing, 2499 each) + 1 x Wireless Headphones (SKU-001, electronics, 2999). Subtotal INR 5498.00, eligible (clothing) subtotal INR 2499.00, code `BONUS15`, order date 2026-12-01.
Result: applied=True, discount_amount=INR 300.00, final_total=INR 5198.00, reason="applied". (15% of INR 2499.00 = INR 374.85, capped at INR 300.)

Second example (rejection): cart 1 x Wireless Headphones (SKU-001, electronics, 2999). Eligible (clothing) subtotal INR 0.00 is below the INR 1999 minimum, so applied=False, discount_amount=INR 0.00, final_total=INR 2999.00, reason="below_min_spend".

## Acceptance criteria
- All rules above hold for arbitrary carts, codes and dates — not just the worked example.
- Existing cart/inventory/search behaviour is unchanged (regression tests must pass).
- Edge cases: empty cart, exactly-at-threshold eligible subtotal, order on the expiry date, mixed-category carts, discount hitting the cap.
