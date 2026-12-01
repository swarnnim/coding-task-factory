# Add loyalty points to shopcore

## Context
You are working in the `shopcore` codebase (starting version 1.0.0).
Implement the feature in `shopcore/feature.py`. Do not change existing
module behaviour.

## API to implement
```python
loyalty_checkout(subtotal, points_balance, redeem_points=0) -> LoyaltyResult
```
`LoyaltyResult` fields: `subtotal`, `redeem_value`, `payable` (floats), `points_used`, `points_earned`, `new_balance` (ints).

## Rules
- Negative subtotal, balance or redeem_points raises `ValueError`. Redeeming more points than the balance raises `ValueError`.
- Redemption minimum: redeeming 1..49 points raises `ValueError` (redeem 0, or at least 50).
- Each point is worth INR 2.0. Redemption value is capped at 30% of the subtotal: `points_used` is the largest whole number of points whose value does not exceed that cap (and never more than requested).
- `payable = subtotal - redeem_value` (money rounded to 2dp).
- Earn: 15 points for each **full** INR 100 of the payable amount (after redemption). Partial hundreds earn nothing.
- `new_balance = points_balance - points_used + points_earned`.

## Worked example
subtotal=INR 2000.00, balance=500, redeem=50.
Result: redeem_value=INR 100.00, points_used=50, payable=INR 1900.00, points_earned=285, new_balance=735.

## Acceptance criteria
- Rules hold for arbitrary subtotals, balances and redemption requests.
- Regression behaviour unchanged.
- Edge cases: redeem exactly at the minimum, redemption hitting the percent cap, payable just below/above a full-100 boundary, zero subtotal.
