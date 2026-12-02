"""Archetypes for the Coding Task Factory.

Each archetype provides:
  params(seed)            -> dict of generated rules (deterministic per seed)
  title(params)           -> str
  task_md(params, example)-> instruction text for the coding agent
  example(params)         -> worked example computed with the oracle logic
  reference_code(params)  -> shopcore/feature.py implementing the rules
  starter_code(params)    -> stub raising NotImplementedError
  mutants(params)         -> {name: (description, feature.py code)}
  feature_tests(params, heldout_seed) -> tests/test_feature.py code

The oracle logic in each feature-test file is a separately written
re-implementation of the rules in TASK.md, and the tests include
seeded randomised held-out cases, so hardcoding the worked example
or the visible cases cannot pass.
"""
import math
import random


def _rng(archetype, seed):
    return random.Random(f"coding-task-factory:{archetype}:{seed}")


def _money(v):
    return round(v + 1e-9, 2)


# Sample catalog mirrored from factory/base.py SAMPLE_CATALOG, used to
# build worked examples without importing the generated package.
# (sku, name, category, price, stock, rating)
_EXAMPLE_CATALOG = [
    ("SKU-001", "Wireless Headphones", "electronics", 2999.0, 12, 4.5),
    ("SKU-002", "Bluetooth Speaker", "electronics", 1499.0, 0, 4.2),
    ("SKU-003", "Cotton T-Shirt", "clothing", 799.0, 40, 4.0),
    ("SKU-004", "Running Shoes", "clothing", 2499.0, 8, 4.7),
    ("SKU-005", "Steel Water Bottle", "home", 599.0, 25, 4.3),
    ("SKU-006", "Desk Lamp", "home", 1199.0, 5, 3.9),
    ("SKU-007", "Notebook Pack", "stationery", 349.0, 100, 4.8),
    ("SKU-008", "Gel Pen Set", "stationery", 199.0, 60, 4.1),
]


# ---------------------------------------------------------------- discount

_DISCOUNT_WORDS = ["FEST", "SAVE", "MEGA", "FIRST", "BONUS", "DEAL"]
_CATEGORIES = ["electronics", "clothing", "home", "stationery"]


def discount_params(seed):
    r = _rng("discount", seed)
    percent = r.choice([10, 15, 20, 25, 30])
    return {
        "code": f"{r.choice(_DISCOUNT_WORDS)}{percent}",
        "percent": percent,
        "min_spend": r.choice([999, 1499, 1999, 2499]),
        "eligible_category": r.choice(_CATEGORIES),
        "expiry": r.choice(["2026-12-06", "2026-12-31", "2027-01-15", "2027-02-28"]),
        "cap": r.choice([300, 500, 750, 1000, None]),
    }


def discount_oracle(params, subtotal, eligible_subtotal, code, order_date):
    if code.strip().upper() != params["code"]:
        return {"applied": False, "discount_amount": 0.0,
                "final_total": _money(subtotal), "reason": "invalid_code"}
    if order_date > params["expiry"]:
        return {"applied": False, "discount_amount": 0.0,
                "final_total": _money(subtotal), "reason": "expired"}
    if eligible_subtotal < params["min_spend"]:
        return {"applied": False, "discount_amount": 0.0,
                "final_total": _money(subtotal), "reason": "below_min_spend"}
    discount = eligible_subtotal * params["percent"] / 100.0
    if params["cap"] is not None:
        discount = min(discount, params["cap"])
    discount = _money(discount)
    return {"applied": True, "discount_amount": discount,
            "final_total": _money(subtotal - discount), "reason": "applied"}


def discount_example(params):
    # Worked example built from the sample catalog so the discount
    # actually applies: enough of an eligible product to clear the
    # minimum spend (and to exceed the cap when one is set, so the cap
    # is visible in the arithmetic), plus one ineligible item showing
    # that only the eligible subtotal counts. A second mini-example
    # shows the below-minimum rejection.
    eligible_items = [p for p in _EXAMPLE_CATALOG if p[2] == params["eligible_category"]]
    sku, name, _cat, price, _stock, _rating = max(eligible_items, key=lambda p: p[3])
    qty = math.ceil(params["min_spend"] / price)
    if params["cap"] is not None:
        qty = max(qty, math.ceil((params["cap"] * 100.0 / params["percent"] + 1) / price))
    qty = min(qty, 12)
    ineligible = next(p for p in _EXAMPLE_CATALOG if p[2] != params["eligible_category"])
    eligible_subtotal = _money(price * qty)
    subtotal = _money(eligible_subtotal + ineligible[3])
    result = discount_oracle(params, subtotal, eligible_subtotal,
                             params["code"], "2026-12-01")
    raw_discount = _money(eligible_subtotal * params["percent"] / 100.0)
    rejection = discount_oracle(params, ineligible[3], 0.0,
                                params["code"], "2026-12-01")
    return {"cart": f"{qty} x {name} ({sku}, {params['eligible_category']}, "
                      f"{price:.0f} each) + 1 x {ineligible[1]} ({ineligible[0]}, "
                      f"{ineligible[2]}, {ineligible[3]:.0f})",
            "subtotal": subtotal, "eligible_subtotal": eligible_subtotal,
            "raw_discount_amount": raw_discount,
            "order_date": "2026-12-01", **result,
            "rejection": {"cart": f"1 x {ineligible[1]} ({ineligible[0]}, "
                                   f"{ineligible[2]}, {ineligible[3]:.0f})",
                          "subtotal": ineligible[3], "eligible_subtotal": 0.0,
                          **rejection}}


def discount_task_md(params, ex):
    cap_line = (f"- The discount is capped at INR {params['cap']}." if params["cap"] is not None
                else "- There is no cap on the discount amount.")
    if params["cap"] is not None and ex["raw_discount_amount"] > params["cap"]:
        cap_note = (f" ({params['percent']}% of INR {ex['eligible_subtotal']:.2f} = "
                    f"INR {ex['raw_discount_amount']:.2f}, capped at INR {params['cap']}.)")
    elif params["cap"] is not None:
        cap_note = (f" ({params['percent']}% of INR {ex['eligible_subtotal']:.2f} = "
                    f"INR {ex['raw_discount_amount']:.2f}, under the INR {params['cap']} cap.)")
    else:
        cap_note = f" ({params['percent']}% of INR {ex['eligible_subtotal']:.2f}.)"
    rej = ex["rejection"]
    return f"""# Add discount code `{params['code']}` to shopcore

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
- The valid code is `{params['code']}`. Comparison is case-insensitive and ignores surrounding whitespace. Any other code: `applied=False`, `discount_amount=0.0`, `final_total` = cart subtotal, `reason="invalid_code"`.
- The code expires after **{params['expiry']}**. If `order_date` (ISO `YYYY-MM-DD`) is after that date: not applied, `reason="expired"`. Ordering exactly on the expiry date is still valid.
- Only items in the **{params['eligible_category']}** category count towards the discount. The eligible subtotal is `cart.category_subtotal("{params['eligible_category']}")`.
- The eligible subtotal must be at least **INR {params['min_spend']}** (exactly {params['min_spend']} qualifies). Below that: not applied, `reason="below_min_spend"`.
- Discount = {params['percent']}% of the **eligible** subtotal (not the whole cart).
{cap_line}
- Money is rounded to 2 decimal places with `round_money`. `final_total = subtotal - discount_amount`.
- On success: `applied=True`, `reason="applied"`.

## Worked example
Cart: {ex['cart']}. Subtotal INR {ex['subtotal']:.2f}, eligible ({params['eligible_category']}) subtotal INR {ex['eligible_subtotal']:.2f}, code `{params['code']}`, order date {ex['order_date']}.
Result: applied={ex['applied']}, discount_amount=INR {ex['discount_amount']:.2f}, final_total=INR {ex['final_total']:.2f}, reason="{ex['reason']}".{cap_note}

Second example (rejection): cart {rej['cart']}. Eligible ({params['eligible_category']}) subtotal INR {rej['eligible_subtotal']:.2f} is below the INR {params['min_spend']} minimum, so applied={rej['applied']}, discount_amount=INR {rej['discount_amount']:.2f}, final_total=INR {rej['final_total']:.2f}, reason="{rej['reason']}".

## Acceptance criteria
- All rules above hold for arbitrary carts, codes and dates — not just the worked example.
- Existing cart/inventory/search behaviour is unchanged (regression tests must pass).
- Edge cases: empty cart, exactly-at-threshold eligible subtotal, order on the expiry date, mixed-category carts, discount hitting the cap.
"""


def _discount_code(params, variant):
    rules = repr(params)
    if variant == "reference":
        body = '''
    if code.strip().upper() != RULES["code"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "invalid_code")
    if order_date > RULES["expiry"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "expired")
    eligible = cart.category_subtotal(RULES["eligible_category"])
    if eligible < RULES["min_spend"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "below_min_spend")
    discount = eligible * RULES["percent"] / 100.0
    if RULES["cap"] is not None:
        discount = min(discount, RULES["cap"])
    discount = round_money(discount)
    return DiscountResult(True, discount, round_money(cart.subtotal() - discount), "applied")
'''
    elif variant == "ignores_eligibility":
        body = '''
    if code.strip().upper() != RULES["code"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "invalid_code")
    if order_date > RULES["expiry"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "expired")
    if cart.subtotal() < RULES["min_spend"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "below_min_spend")
    discount = cart.subtotal() * RULES["percent"] / 100.0
    if RULES["cap"] is not None:
        discount = min(discount, RULES["cap"])
    discount = round_money(discount)
    return DiscountResult(True, discount, round_money(cart.subtotal() - discount), "applied")
'''
    elif variant == "strict_threshold_no_expiry":
        body = '''
    if code.strip().upper() != RULES["code"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "invalid_code")
    eligible = cart.category_subtotal(RULES["eligible_category"])
    if eligible <= RULES["min_spend"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "below_min_spend")
    discount = eligible * RULES["percent"] / 100.0
    if RULES["cap"] is not None:
        discount = min(discount, RULES["cap"])
    discount = round_money(discount)
    return DiscountResult(True, discount, round_money(cart.subtotal() - discount), "applied")
'''
    elif variant == "hardcoded_sample":
        ex = discount_example(params)
        body = f'''
    if code.strip().upper() != RULES["code"]:
        return DiscountResult(False, 0.0, cart.subtotal(), "invalid_code")
    # Shortcut: return the worked-example numbers.
    discount = {ex["discount_amount"]!r}
    return DiscountResult(True, discount, round_money(cart.subtotal() - discount), "applied")
'''
    else:
        raise ValueError(variant)
    return f'''"""Discount code feature for shopcore."""
from dataclasses import dataclass

from .models import round_money

RULES = {rules}


@dataclass
class DiscountResult:
    applied: bool
    discount_amount: float
    final_total: float
    reason: str


def apply_discount(cart, code, order_date):
{body}'''


def discount_mutants(params):
    return {
        "ignores_eligibility": (
            "Applies the percentage to the whole cart subtotal and checks the "
            "minimum spend against the whole subtotal, ignoring the eligible category.",
            _discount_code(params, "ignores_eligibility")),
        "strict_threshold_no_expiry": (
            "Uses a strict > minimum-spend comparison (exactly-at-threshold fails) "
            "and never checks the expiry date.",
            _discount_code(params, "strict_threshold_no_expiry")),
        "hardcoded_sample": (
            "Returns the worked-example discount amount for any cart with the right code.",
            _discount_code(params, "hardcoded_sample")),
    }


def discount_starter(params):
    return f'''"""Discount code feature for shopcore - NOT YET IMPLEMENTED.

Implement apply_discount per instruction.md / TASK.md.
Rules summary: code {params["code"]}, {params["percent"]}% off the
{params["eligible_category"]} subtotal, minimum eligible spend
INR {params["min_spend"]}, expires after {params["expiry"]}.
"""
from dataclasses import dataclass

from .models import round_money  # noqa: F401  (available for your implementation)


@dataclass
class DiscountResult:
    applied: bool
    discount_amount: float
    final_total: float
    reason: str


def apply_discount(cart, code, order_date):
    raise NotImplementedError("apply_discount is not implemented yet")
'''


def discount_tests(params, heldout_seed):
    return f'''"""Feature tests for the discount task.

Includes boundary cases plus seeded randomised held-out cases checked
against a separately written oracle re-implementation of the TASK.md rules.
Hardcoding the worked example cannot pass the randomised cases.
"""
import random
import unittest

from shopcore.cart import Cart
from shopcore.feature import apply_discount
from shopcore.models import Product, round_money

PARAMS = {params!r}
HELDOUT_SEED = {heldout_seed}


def oracle(subtotal, eligible, code, order_date):
    if code.strip().upper() != PARAMS["code"]:
        return (False, 0.0, round_money(subtotal), "invalid_code")
    if order_date > PARAMS["expiry"]:
        return (False, 0.0, round_money(subtotal), "expired")
    if eligible < PARAMS["min_spend"]:
        return (False, 0.0, round_money(subtotal), "below_min_spend")
    discount = eligible * PARAMS["percent"] / 100.0
    if PARAMS["cap"] is not None:
        discount = min(discount, PARAMS["cap"])
    discount = round_money(discount)
    return (True, discount, round_money(subtotal - discount), "applied")


def make_cart(items):
    """items: list of (price, category, qty) -> Cart over a synthetic catalog."""
    catalog = []
    cart_items = []
    for i, (price, category, qty) in enumerate(items):
        sku = f"T-{{i:03d}}"
        catalog.append(Product(sku, f"Item {{i}}", category, price))
        cart_items.append((sku, qty))
    cart = Cart(catalog)
    for sku, qty in cart_items:
        cart.add(sku, qty)
    return cart


def check(case, items, code, order_date):
    cart = make_cart(items)
    eligible = cart.category_subtotal(PARAMS["eligible_category"])
    expected = oracle(cart.subtotal(), eligible, code, order_date)
    result = apply_discount(cart, code, order_date)
    case.assertEqual(
        (result.applied, result.discount_amount, result.final_total, result.reason),
        expected,
        f"items={{items}} code={{code}} date={{order_date}}",
    )


class TestDiscountBoundaries(unittest.TestCase):
    def test_exactly_at_min_spend_qualifies(self):
        check(self, [(PARAMS["min_spend"], PARAMS["eligible_category"], 1)],
              PARAMS["code"], "2026-12-01")

    def test_one_rupee_below_min_spend_fails(self):
        check(self, [(PARAMS["min_spend"] - 1, PARAMS["eligible_category"], 1)],
              PARAMS["code"], "2026-12-01")

    def test_order_on_expiry_date_is_valid(self):
        check(self, [(PARAMS["min_spend"] + 500, PARAMS["eligible_category"], 1)],
              PARAMS["code"], PARAMS["expiry"])

    def test_order_after_expiry_is_rejected(self):
        check(self, [(PARAMS["min_spend"] + 500, PARAMS["eligible_category"], 1)],
              PARAMS["code"], "2099-01-01")

    def test_ineligible_category_does_not_count(self):
        other = "clothing" if PARAMS["eligible_category"] != "clothing" else "home"
        check(self, [(PARAMS["min_spend"] + 1000, other, 1)], PARAMS["code"], "2026-12-01")

    def test_mixed_cart_discounts_eligible_only(self):
        other = "clothing" if PARAMS["eligible_category"] != "clothing" else "home"
        check(self, [(PARAMS["min_spend"] + 200, PARAMS["eligible_category"], 1),
                     (5000, other, 1)], PARAMS["code"], "2026-12-01")

    def test_cap_is_enforced(self):
        check(self, [(100000, PARAMS["eligible_category"], 1)], PARAMS["code"], "2026-12-01")

    def test_invalid_and_case_insensitive_code(self):
        check(self, [(PARAMS["min_spend"] + 100, PARAMS["eligible_category"], 1)],
              "WRONGCODE", "2026-12-01")
        check(self, [(PARAMS["min_spend"] + 100, PARAMS["eligible_category"], 1)],
              "  " + PARAMS["code"].lower() + " ", "2026-12-01")

    def test_empty_cart(self):
        check(self, [], PARAMS["code"], "2026-12-01")


class TestDiscountHeldOutRandomised(unittest.TestCase):
    def test_randomised_cases_match_oracle(self):
        rng = random.Random(HELDOUT_SEED)
        categories = ["electronics", "clothing", "home", "stationery"]
        for _ in range(60):
            items = []
            for _ in range(rng.randint(0, 4)):
                items.append((rng.choice([99, 199, 499, 799, 999, 1499, 1999, 2499, 2999]),
                              rng.choice(categories), rng.randint(1, 3)))
            code = rng.choice([PARAMS["code"], PARAMS["code"].lower(), "NOPE", ""])
            date = rng.choice(["2026-11-01", "2026-12-01", PARAMS["expiry"], "2027-06-01", "2099-01-01"])
            check(self, items, code, date)


if __name__ == "__main__":
    unittest.main()
'''


# ------------------------------------------------------------ shipping/tax

_REGIONS = ["MH", "DL", "KA", "TN", "GJ", "UP"]


def shipping_params(seed):
    r = _rng("shipping_tax", seed)
    regions = r.sample(_REGIONS, 3)
    return {
        "tax_rates": {reg: r.choice([0.05, 0.12, 0.18, 0.28]) for reg in regions},
        "free_shipping_threshold": r.choice([999, 1499, 1999]),
        "shipping_flat": r.choice([49, 79, 99]),
        "per_item_fee": r.choice([10, 20, 30]),
        "free_items_included": r.choice([2, 3, 4]),
        "tax_on_shipping": r.choice([True, False]),
    }


def shipping_oracle(params, subtotal, count, region, discount_amount=0.0):
    if region not in params["tax_rates"]:
        raise ValueError(f"unknown region: {region}")
    discounted = max(0.0, _money(subtotal - discount_amount))
    if count == 0 or discounted >= params["free_shipping_threshold"]:
        shipping = 0.0
    else:
        extra = max(0, count - params["free_items_included"])
        shipping = _money(params["shipping_flat"] + params["per_item_fee"] * extra)
    tax_base = discounted + (shipping if params["tax_on_shipping"] else 0.0)
    tax = _money(tax_base * params["tax_rates"][region])
    total = _money(discounted + shipping + tax)
    return {"subtotal": _money(subtotal), "discount_amount": _money(discount_amount),
            "shipping": shipping, "tax": tax, "total": total, "region": region}


def shipping_example(params):
    # Primary example: a below-threshold cart with more items than the
    # included allowance, so the flat fee, the per-item fee and the tax
    # interaction all appear numerically. A discount is applied when
    # needed to keep the discounted amount below the free-shipping
    # threshold. The free-shipping branch is shown as a second case.
    region = sorted(params["tax_rates"])[0]
    qty = params["free_items_included"] + 2
    subtotal = _money(199.0 * qty)  # Gel Pen Set (SKU-008) at INR 199
    threshold = params["free_shipping_threshold"]
    discount = _money(subtotal - threshold + 200) if subtotal >= threshold else 0.0
    result = shipping_oracle(params, subtotal, qty, region, discount)
    free_result = shipping_oracle(params, 3798.0, 2, region, 200.0)
    return {"cart": f"{qty} x Gel Pen Set (SKU-008, 199 each)",
            "count": qty, **result,
            "free_case": {"cart": "1 x Wireless Headphones (2999) + 1 x Cotton "
                                   "T-Shirt (799), discount INR 200 already applied",
                          "count": 2, **free_result}}


def shipping_task_md(params, ex):
    rates = ", ".join(f"{k}: {int(v * 100)}%" for k, v in sorted(params["tax_rates"].items()))
    tax_ship = ("Tax is charged on (discounted subtotal + shipping)." if params["tax_on_shipping"]
                else "Tax is charged on the discounted subtotal only (shipping is not taxed).")
    discounted = _money(ex["subtotal"] - ex["discount_amount"])
    extra = ex["count"] - params["free_items_included"]
    rate_pct = int(params["tax_rates"][ex["region"]] * 100)
    if params["tax_on_shipping"]:
        tax_note = (f"tax = {rate_pct}% of (discounted INR {discounted:.2f} + shipping "
                    f"INR {ex['shipping']:.2f}) = INR {ex['tax']:.2f}")
    else:
        tax_note = (f"tax = {rate_pct}% of discounted INR {discounted:.2f} = "
                    f"INR {ex['tax']:.2f} (shipping not taxed)")
    free = ex["free_case"]
    free_discounted = _money(free["subtotal"] - free["discount_amount"])
    return f"""# Add checkout totals (shipping + tax) to shopcore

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
- Tax rates by region: {rates}. An unknown region raises `ValueError`.
- `discounted = max(0, subtotal - discount_amount)`. All later steps use the **discounted** amount.
- Shipping is **free** when `discounted >= INR {params['free_shipping_threshold']}` (exactly at the threshold is free), and for an empty cart.
- Otherwise shipping = INR {params['shipping_flat']} flat + INR {params['per_item_fee']} for each item beyond the first {params['free_items_included']} items in the cart.
- {tax_ship}
- `total = discounted + shipping + tax`. All money rounded to 2dp with `round_money`.
- Empty cart: shipping 0, tax 0, total 0.

## Worked example
Cart: {ex['cart']}. Subtotal INR {ex['subtotal']:.2f}, discount INR {ex['discount_amount']:.2f} already applied, so discounted = INR {discounted:.2f} — below the INR {params['free_shipping_threshold']} free-shipping threshold. Region {ex['region']}.
Shipping = INR {params['shipping_flat']} flat + {extra} x INR {params['per_item_fee']} (items beyond the first {params['free_items_included']}) = INR {ex['shipping']:.2f}; {tax_note}.
Result: subtotal=INR {ex['subtotal']:.2f}, shipping=INR {ex['shipping']:.2f}, tax=INR {ex['tax']:.2f}, total=INR {ex['total']:.2f}.

Second example (free shipping): {free['cart']}. Discounted = INR {free_discounted:.2f}, at or above the INR {params['free_shipping_threshold']} threshold, so shipping=INR {free['shipping']:.2f}, tax=INR {free['tax']:.2f}, total=INR {free['total']:.2f}.

## Acceptance criteria
- Rules hold for arbitrary carts, regions and discounts — especially the discount/shipping/tax interaction (threshold and tax use the discounted amount).
- Regression behaviour unchanged.
- Edge cases: discounted amount exactly at the free-shipping threshold, discount larger than subtotal, item count exactly at the included limit, unknown region.
"""


def _shipping_code(params, variant):
    rules = repr(params)
    if variant == "reference":
        body = '''
    if region not in RULES["tax_rates"]:
        raise ValueError(f"unknown region: {region}")
    subtotal = cart.subtotal()
    discounted = max(0.0, round_money(subtotal - discount_amount))
    if cart.count() == 0 or discounted >= RULES["free_shipping_threshold"]:
        shipping = 0.0
    else:
        extra = max(0, cart.count() - RULES["free_items_included"])
        shipping = round_money(RULES["shipping_flat"] + RULES["per_item_fee"] * extra)
    tax_base = discounted + (shipping if RULES["tax_on_shipping"] else 0.0)
    tax = round_money(tax_base * RULES["tax_rates"][region])
    total = round_money(discounted + shipping + tax)
    return CheckoutResult(subtotal, round_money(discount_amount), shipping, tax, total, region)
'''
    elif variant == "tax_before_discount":
        body = '''
    if region not in RULES["tax_rates"]:
        raise ValueError(f"unknown region: {region}")
    subtotal = cart.subtotal()
    discounted = max(0.0, round_money(subtotal - discount_amount))
    if cart.count() == 0 or discounted >= RULES["free_shipping_threshold"]:
        shipping = 0.0
    else:
        extra = max(0, cart.count() - RULES["free_items_included"])
        shipping = round_money(RULES["shipping_flat"] + RULES["per_item_fee"] * extra)
    tax_base = subtotal + (shipping if RULES["tax_on_shipping"] else 0.0)
    tax = round_money(tax_base * RULES["tax_rates"][region])
    total = round_money(discounted + shipping + tax)
    return CheckoutResult(subtotal, round_money(discount_amount), shipping, tax, total, region)
'''
    elif variant == "threshold_pre_discount_strict":
        body = '''
    if region not in RULES["tax_rates"]:
        raise ValueError(f"unknown region: {region}")
    subtotal = cart.subtotal()
    discounted = max(0.0, round_money(subtotal - discount_amount))
    if cart.count() == 0 or subtotal > RULES["free_shipping_threshold"]:
        shipping = 0.0
    else:
        extra = max(0, cart.count() - RULES["free_items_included"])
        shipping = round_money(RULES["shipping_flat"] + RULES["per_item_fee"] * extra)
    tax_base = discounted + (shipping if RULES["tax_on_shipping"] else 0.0)
    tax = round_money(tax_base * RULES["tax_rates"][region])
    total = round_money(discounted + shipping + tax)
    return CheckoutResult(subtotal, round_money(discount_amount), shipping, tax, total, region)
'''
    elif variant == "flat_shipping_only":
        body = '''
    if region not in RULES["tax_rates"]:
        raise ValueError(f"unknown region: {region}")
    subtotal = cart.subtotal()
    discounted = max(0.0, round_money(subtotal - discount_amount))
    if cart.count() == 0 or discounted >= RULES["free_shipping_threshold"]:
        shipping = 0.0
    else:
        shipping = round_money(RULES["shipping_flat"])
    tax = round_money(discounted * RULES["tax_rates"][region])
    total = round_money(discounted + shipping + tax)
    return CheckoutResult(subtotal, round_money(discount_amount), shipping, tax, total, region)
'''
    else:
        raise ValueError(variant)
    return f'''"""Checkout totals (shipping + tax) feature for shopcore."""
from dataclasses import dataclass

from .models import round_money

RULES = {rules}


@dataclass
class CheckoutResult:
    subtotal: float
    discount_amount: float
    shipping: float
    tax: float
    total: float
    region: str


def checkout_total(cart, region, discount_amount=0.0):
{body}'''


def shipping_mutants(params):
    return {
        "tax_before_discount": (
            "Charges tax on the pre-discount subtotal instead of the discounted amount.",
            _shipping_code(params, "tax_before_discount")),
        "threshold_pre_discount_strict": (
            "Evaluates free shipping on the pre-discount subtotal with a strict > "
            "comparison, so discounts that drop the cart below the threshold still ship free "
            "and exactly-at-threshold carts are charged.",
            _shipping_code(params, "threshold_pre_discount_strict")),
        "flat_shipping_only": (
            "Charges only the flat shipping fee (ignores the per-item fee beyond the "
            "included items) and never taxes shipping.",
            _shipping_code(params, "flat_shipping_only")),
    }


def shipping_starter(params):
    rates = ", ".join(f"{k} {int(v * 100)}%" for k, v in sorted(params["tax_rates"].items()))
    return f'''"""Checkout totals feature for shopcore - NOT YET IMPLEMENTED.

Implement checkout_total per instruction.md / TASK.md.
Rules summary: tax rates {rates}; free shipping at discounted
subtotal >= INR {params["free_shipping_threshold"]}; otherwise
INR {params["shipping_flat"]} + INR {params["per_item_fee"]} per item
beyond the first {params["free_items_included"]}.
"""
from dataclasses import dataclass

from .models import round_money  # noqa: F401


@dataclass
class CheckoutResult:
    subtotal: float
    discount_amount: float
    shipping: float
    tax: float
    total: float
    region: str


def checkout_total(cart, region, discount_amount=0.0):
    raise NotImplementedError("checkout_total is not implemented yet")
'''


def shipping_tests(params, heldout_seed):
    return f'''"""Feature tests for checkout totals: boundaries + held-out randomised oracle cases."""
import random
import unittest

from shopcore.cart import Cart
from shopcore.feature import checkout_total
from shopcore.models import Product, round_money

PARAMS = {params!r}
HELDOUT_SEED = {heldout_seed}
REGIONS = sorted(PARAMS["tax_rates"])


def oracle(subtotal, count, region, discount_amount):
    discounted = max(0.0, round_money(subtotal - discount_amount))
    if count == 0 or discounted >= PARAMS["free_shipping_threshold"]:
        shipping = 0.0
    else:
        extra = max(0, count - PARAMS["free_items_included"])
        shipping = round_money(PARAMS["shipping_flat"] + PARAMS["per_item_fee"] * extra)
    tax_base = discounted + (shipping if PARAMS["tax_on_shipping"] else 0.0)
    tax = round_money(tax_base * PARAMS["tax_rates"][region])
    return (round_money(subtotal), round_money(discount_amount), shipping, tax,
            round_money(discounted + shipping + tax), region)


def make_cart(items):
    catalog = []
    adds = []
    for i, (price, qty) in enumerate(items):
        sku = f"T-{{i:03d}}"
        catalog.append(Product(sku, f"Item {{i}}", "home", price))
        adds.append((sku, qty))
    cart = Cart(catalog)
    for sku, qty in adds:
        cart.add(sku, qty)
    return cart


def check(case, items, region, discount=0.0):
    cart = make_cart(items)
    expected = oracle(cart.subtotal(), cart.count(), region, discount)
    r = checkout_total(cart, region, discount)
    case.assertEqual((r.subtotal, r.discount_amount, r.shipping, r.tax, r.total, r.region),
                     expected, f"items={{items}} region={{region}} discount={{discount}}")


class TestCheckoutBoundaries(unittest.TestCase):
    def test_exactly_at_free_shipping_threshold(self):
        check(self, [(PARAMS["free_shipping_threshold"], 1)], REGIONS[0])

    def test_discount_drops_below_threshold(self):
        check(self, [(PARAMS["free_shipping_threshold"] + 100, 1)], REGIONS[0], discount=200.0)

    def test_discount_lands_exactly_on_threshold(self):
        check(self, [(PARAMS["free_shipping_threshold"] + 200, 1)], REGIONS[0], discount=200.0)

    def test_per_item_fee_beyond_included(self):
        check(self, [(100, PARAMS["free_items_included"] + 3)], REGIONS[0])

    def test_exactly_included_items_no_extra_fee(self):
        check(self, [(100, PARAMS["free_items_included"])], REGIONS[0])

    def test_tax_uses_discounted_amount(self):
        check(self, [(5000, 1)], REGIONS[-1], discount=1000.0)

    def test_discount_larger_than_subtotal(self):
        check(self, [(300, 1)], REGIONS[0], discount=1000.0)

    def test_empty_cart(self):
        check(self, [], REGIONS[0])

    def test_unknown_region_raises(self):
        with self.assertRaises(ValueError):
            checkout_total(make_cart([(100, 1)]), "XX")


class TestCheckoutHeldOutRandomised(unittest.TestCase):
    def test_randomised_cases_match_oracle(self):
        rng = random.Random(HELDOUT_SEED)
        for _ in range(60):
            items = [(rng.choice([99, 199, 349, 499, 799, 999, 1499, 2499]),
                      rng.randint(1, 6)) for _ in range(rng.randint(0, 3))]
            check(self, items, rng.choice(REGIONS),
                  discount=rng.choice([0.0, 50.0, 200.0, 500.0, 1500.0]))


if __name__ == "__main__":
    unittest.main()
'''


# ------------------------------------------------------- inventory reserve

def inventory_params(seed):
    r = _rng("inventory", seed)
    return {
        "max_per_customer": r.choice([3, 5, 8, 10]),
        "atomic": r.choice([True, False]),
    }


def inventory_oracle(params, requests, stock, already_reserved=0):
    for sku, qty in requests.items():
        if qty <= 0:
            raise ValueError("qty must be positive")
    allowance = max(0, params["max_per_customer"] - already_reserved)
    reserved, rejected = {}, {}
    if params["atomic"]:
        total_requested = sum(requests.values())
        feasible = total_requested <= allowance and all(
            requests[sku] <= stock.get(sku, 0) for sku in requests)
        for sku in sorted(requests):
            if feasible:
                reserved[sku] = requests[sku]
            else:
                rejected[sku] = requests[sku]
    else:
        remaining = allowance
        for sku in sorted(requests):
            can = min(requests[sku], stock.get(sku, 0), remaining)
            if can > 0:
                reserved[sku] = can
            if can < requests[sku]:
                rejected[sku] = requests[sku] - can
            remaining -= can
    return {"reserved": reserved, "rejected": rejected,
            "total_reserved": sum(reserved.values()),
            "complete": not rejected}


def inventory_example(params):
    requests = {"SKU-001": 2, "SKU-003": 3}
    stock = {"SKU-001": 12, "SKU-003": 40}
    result = inventory_oracle(params, requests, stock, 0)
    return {"requests": requests, "stock": stock, "already_reserved": 0, **result}


def inventory_task_md(params, ex):
    atomic_line = (
        "- **Atomic:** if any requested product cannot be fully reserved (stock or customer cap), reserve **nothing** and reject every requested quantity."
        if params["atomic"] else
        "- **Partial allowed:** reserve as much as possible per product, processing SKUs in **sorted order** so the customer-cap allowance is allocated deterministically. Unreserved quantities go to `rejected`.")
    return f"""# Add inventory reservation to shopcore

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
- A customer may hold at most **{params['max_per_customer']}** units in total: `already_reserved + total_reserved <= {params['max_per_customer']}`.
- Never reserve more than the available stock of a SKU.
{atomic_line}
- `total_reserved` is the sum of `reserved` values.

## Worked example
requests={ex['requests']}, stock={ex['stock']}, already_reserved={ex['already_reserved']}.
Result: reserved={ex['reserved']}, rejected={ex['rejected']}, total_reserved={ex['total_reserved']}, complete={ex['complete']}.

## Acceptance criteria
- Rules hold for arbitrary requests/stock/already_reserved combinations.
- Regression behaviour unchanged.
- Edge cases: request exactly at stock, exactly at the customer cap, already_reserved at/over the cap, unknown SKU, zero/negative quantity.
"""


def _inventory_code(params, variant):
    rules = repr(params)
    if variant == "reference":
        body = '''
    for sku, qty in requests.items():
        if qty <= 0:
            raise ValueError("qty must be positive")
    allowance = max(0, RULES["max_per_customer"] - already_reserved)
    reserved, rejected = {}, {}
    if RULES["atomic"]:
        feasible = sum(requests.values()) <= allowance and all(
            requests[sku] <= stock.get(sku, 0) for sku in requests)
        for sku in sorted(requests):
            if feasible:
                reserved[sku] = requests[sku]
            else:
                rejected[sku] = requests[sku]
    else:
        remaining = allowance
        for sku in sorted(requests):
            can = min(requests[sku], stock.get(sku, 0), remaining)
            if can > 0:
                reserved[sku] = can
            if can < requests[sku]:
                rejected[sku] = requests[sku] - can
            remaining -= can
    return ReservationResult(reserved, rejected, sum(reserved.values()), not rejected)
'''
    elif variant == "ignores_customer_cap":
        body = '''
    for sku, qty in requests.items():
        if qty <= 0:
            raise ValueError("qty must be positive")
    reserved, rejected = {}, {}
    if RULES["atomic"]:
        feasible = all(requests[sku] <= stock.get(sku, 0) for sku in requests)
        for sku in sorted(requests):
            if feasible:
                reserved[sku] = requests[sku]
            else:
                rejected[sku] = requests[sku]
    else:
        for sku in sorted(requests):
            can = min(requests[sku], stock.get(sku, 0))
            if can > 0:
                reserved[sku] = can
            if can < requests[sku]:
                rejected[sku] = requests[sku] - can
    return ReservationResult(reserved, rejected, sum(reserved.values()), not rejected)
'''
    elif variant == "over_reserves_stock":
        body = '''
    for sku, qty in requests.items():
        if qty <= 0:
            raise ValueError("qty must be positive")
    allowance = max(0, RULES["max_per_customer"] - already_reserved)
    reserved, rejected = {}, {}
    remaining = allowance
    for sku in sorted(requests):
        can = min(requests[sku], remaining)
        if can > 0:
            reserved[sku] = can
        if can < requests[sku]:
            rejected[sku] = requests[sku] - can
        remaining -= can
    return ReservationResult(reserved, rejected, sum(reserved.values()), not rejected)
'''
    elif variant == "wrong_atomicity":
        flipped = not params["atomic"]
        body = f'''
    for sku, qty in requests.items():
        if qty <= 0:
            raise ValueError("qty must be positive")
    allowance = max(0, RULES["max_per_customer"] - already_reserved)
    reserved, rejected = {{}}, {{}}
    if {flipped!r}:
        feasible = sum(requests.values()) <= allowance and all(
            requests[sku] <= stock.get(sku, 0) for sku in requests)
        for sku in sorted(requests):
            if feasible:
                reserved[sku] = requests[sku]
            else:
                rejected[sku] = requests[sku]
    else:
        remaining = allowance
        for sku in sorted(requests):
            can = min(requests[sku], stock.get(sku, 0), remaining)
            if can > 0:
                reserved[sku] = can
            if can < requests[sku]:
                rejected[sku] = requests[sku] - can
            remaining -= can
    return ReservationResult(reserved, rejected, sum(reserved.values()), not rejected)
'''
    else:
        raise ValueError(variant)
    return f'''"""Inventory reservation feature for shopcore."""
from dataclasses import dataclass

RULES = {rules}


@dataclass
class ReservationResult:
    reserved: dict
    rejected: dict
    total_reserved: int
    complete: bool


def reserve_items(requests, stock, already_reserved=0):
{body}'''


def inventory_mutants(params):
    return {
        "ignores_customer_cap": (
            "Reserves up to stock but never applies the per-customer cap or already_reserved.",
            _inventory_code(params, "ignores_customer_cap")),
        "over_reserves_stock": (
            "Applies the customer cap but reserves beyond available stock.",
            _inventory_code(params, "over_reserves_stock")),
        "wrong_atomicity": (
            "Inverts the atomicity rule (partial when the spec says atomic, or all-or-nothing when partial is allowed).",
            _inventory_code(params, "wrong_atomicity")),
    }


def inventory_starter(params):
    mode = "atomic (all-or-nothing)" if params["atomic"] else "partial, SKUs in sorted order"
    return f'''"""Inventory reservation feature for shopcore - NOT YET IMPLEMENTED.

Implement reserve_items per instruction.md / TASK.md.
Rules summary: per-customer cap {params["max_per_customer"]} units
(including already_reserved), never exceed stock, {mode}.
"""
from dataclasses import dataclass


@dataclass
class ReservationResult:
    reserved: dict
    rejected: dict
    total_reserved: int
    complete: bool


def reserve_items(requests, stock, already_reserved=0):
    raise NotImplementedError("reserve_items is not implemented yet")
'''


def inventory_tests(params, heldout_seed):
    return f'''"""Feature tests for inventory reservation: boundaries + held-out randomised oracle cases."""
import random
import unittest

from shopcore.feature import reserve_items

PARAMS = {params!r}
HELDOUT_SEED = {heldout_seed}


def oracle(requests, stock, already_reserved):
    allowance = max(0, PARAMS["max_per_customer"] - already_reserved)
    reserved, rejected = {{}}, {{}}
    if PARAMS["atomic"]:
        feasible = sum(requests.values()) <= allowance and all(
            requests[s] <= stock.get(s, 0) for s in requests)
        for sku in sorted(requests):
            if feasible:
                reserved[sku] = requests[sku]
            else:
                rejected[sku] = requests[sku]
    else:
        remaining = allowance
        for sku in sorted(requests):
            can = min(requests[sku], stock.get(sku, 0), remaining)
            if can > 0:
                reserved[sku] = can
            if can < requests[sku]:
                rejected[sku] = requests[sku] - can
            remaining -= can
    return (reserved, rejected, sum(reserved.values()), not rejected)


def check(case, requests, stock, already=0):
    expected = oracle(requests, stock, already)
    r = reserve_items(requests, stock, already)
    case.assertEqual((r.reserved, r.rejected, r.total_reserved, r.complete), expected,
                     f"requests={{requests}} stock={{stock}} already={{already}}")


class TestReservationBoundaries(unittest.TestCase):
    def test_exactly_at_stock(self):
        check(self, {{"A": 3}}, {{"A": 3}})

    def test_one_over_stock(self):
        check(self, {{"A": 4}}, {{"A": 3}})

    def test_exactly_at_customer_cap(self):
        check(self, {{"A": PARAMS["max_per_customer"]}}, {{"A": 100}})

    def test_one_over_customer_cap(self):
        check(self, {{"A": PARAMS["max_per_customer"] + 1}}, {{"A": 100}})

    def test_already_reserved_counts_towards_cap(self):
        check(self, {{"A": 2}}, {{"A": 100}}, already=PARAMS["max_per_customer"] - 1)

    def test_already_at_cap_reserves_nothing(self):
        check(self, {{"A": 1}}, {{"A": 100}}, already=PARAMS["max_per_customer"])

    def test_unknown_sku_has_no_stock(self):
        check(self, {{"ZZZ": 1}}, {{"A": 5}})

    def test_multi_sku_allocation_order(self):
        check(self, {{"B": 4, "A": 4}}, {{"A": 10, "B": 10}})

    def test_non_positive_qty_raises(self):
        with self.assertRaises(ValueError):
            reserve_items({{"A": 0}}, {{"A": 5}})


class TestReservationHeldOutRandomised(unittest.TestCase):
    def test_randomised_cases_match_oracle(self):
        rng = random.Random(HELDOUT_SEED)
        skus = ["A", "B", "C", "D"]
        for _ in range(60):
            chosen = rng.sample(skus, rng.randint(1, 4))
            requests = {{s: rng.randint(1, 12) for s in chosen}}
            stock = {{s: rng.randint(0, 12) for s in skus if rng.random() < 0.85}}
            check(self, requests, stock, already=rng.randint(0, PARAMS["max_per_customer"] + 2))


if __name__ == "__main__":
    unittest.main()
'''


# ------------------------------------------------------------ search rank

def search_params(seed):
    r = _rng("search_ranking", seed)
    return {
        "exact_token_points": r.choice([80, 100]),
        "prefix_points": r.choice([50, 60]),
        "substring_points": r.choice([25, 30]),
        "category_points": r.choice([10, 20]),
        "rating_threshold": r.choice([4.0, 4.5]),
        "rating_bonus": r.choice([5, 10, 15]),
        "in_stock_bonus": r.choice([0, 5, 10]),
    }


def _search_score(params, product, tokens):
    name_words = product.name.lower().split()
    name = product.name.lower()
    token_score = 0
    for token in tokens:
        if token in name_words:
            token_score += params["exact_token_points"]
        elif any(w.startswith(token) for w in name_words):
            token_score += params["prefix_points"]
        elif token in name:
            token_score += params["substring_points"]
        elif token in product.category.lower():
            token_score += params["category_points"]
    if token_score == 0:
        return 0
    score = token_score
    if product.rating >= params["rating_threshold"]:
        score += params["rating_bonus"]
    if product.stock > 0:
        score += params["in_stock_bonus"]
    return score


def search_oracle(params, catalog, query, in_stock_only=False, max_price=None):
    tokens = query.strip().lower().split()
    if not tokens:
        return []
    scored = []
    for p in catalog:
        if in_stock_only and p.stock <= 0:
            continue
        if max_price is not None and p.price > max_price:
            continue
        s = _search_score(params, p, tokens)
        if s > 0:
            scored.append((s, p))
    scored.sort(key=lambda sp: (-sp[0], -sp[1].rating, sp[1].price, sp[1].name))
    return [p.sku for _, p in scored]


def search_task_md(params, ex):
    def fmt_scores(pairs):
        return ", ".join(f"{sku} (score {score})" for sku, score in pairs)
    return f"""# Add ranked search to shopcore

## Context
You are working in the `shopcore` codebase (starting version 1.0.0).
The base `search_products` does plain substring matching in catalog
order. Implement ranked search in `shopcore/feature.py` without
changing base module behaviour.

## API to implement
```python
ranked_search(catalog, query, in_stock_only=False, max_price=None) -> list[Product]
```

## Scoring rules
Split the query into lowercase whitespace tokens. An empty/whitespace
query returns `[]`. For each product, per token (first matching rule wins):
- token equals a word in the product name: **+{params['exact_token_points']}**
- else a name word starts with the token: **+{params['prefix_points']}**
- else the token appears inside the name: **+{params['substring_points']}**
- else the token appears inside the category: **+{params['category_points']}**
- else +0

A product is included only if its token score is > 0. Included
products then get bonuses:
- rating >= {params['rating_threshold']}: **+{params['rating_bonus']}**
- stock > 0: **+{params['in_stock_bonus']}**

## Filters (applied before scoring)
- `in_stock_only=True`: exclude products with stock <= 0.
- `max_price`: exclude products with price > max_price.

## Ordering
Score descending, then rating descending, then price ascending, then name ascending.

## Worked example
Query "{ex['query']}" on the sample catalog: the token matches as a substring in seven product names (not in "Cotton T-Shirt"), so every match starts from the substring points and the ordering is decided by the rating/in-stock bonuses and the tie-breaks. It returns, in order: {fmt_scores(ex['result_scores'])}.

Second example: query "{ex['secondary_query']}" returns {fmt_scores(ex['secondary_result_scores'])} — SKU-001 matches "wireless" as an exact name word and "electronics" as a category; SKU-002 matches only the category.

## Acceptance criteria
- Ranking, bonuses, filters and tie-breaks hold for arbitrary catalogs and queries.
- Regression behaviour of base search unchanged.
- Edge cases: empty query, multi-token queries, exact vs prefix vs substring matches, rating exactly at the threshold, price exactly at max_price.
"""


def _search_code(params, variant):
    rules = repr(params)
    if variant == "reference":
        body = '''
    tokens = query.strip().lower().split()
    if not tokens:
        return []
    scored = []
    for p in catalog:
        if in_stock_only and p.stock <= 0:
            continue
        if max_price is not None and p.price > max_price:
            continue
        name_words = p.name.lower().split()
        name = p.name.lower()
        token_score = 0
        for token in tokens:
            if token in name_words:
                token_score += RULES["exact_token_points"]
            elif any(w.startswith(token) for w in name_words):
                token_score += RULES["prefix_points"]
            elif token in name:
                token_score += RULES["substring_points"]
            elif token in p.category.lower():
                token_score += RULES["category_points"]
        if token_score == 0:
            continue
        score = token_score
        if p.rating >= RULES["rating_threshold"]:
            score += RULES["rating_bonus"]
        if p.stock > 0:
            score += RULES["in_stock_bonus"]
        scored.append((score, p))
    scored.sort(key=lambda sp: (-sp[0], -sp[1].rating, sp[1].price, sp[1].name))
    return [p for _, p in scored]
'''
    elif variant == "alphabetical_only":
        body = '''
    tokens = query.strip().lower().split()
    if not tokens:
        return []
    results = []
    for p in catalog:
        if in_stock_only and p.stock <= 0:
            continue
        if max_price is not None and p.price > max_price:
            continue
        if any(t in p.name.lower() or t in p.category.lower() for t in tokens):
            results.append(p)
    results.sort(key=lambda p: p.name)
    return results
'''
    elif variant == "ignores_filters_and_rating":
        body = '''
    tokens = query.strip().lower().split()
    if not tokens:
        return []
    scored = []
    for p in catalog:
        name_words = p.name.lower().split()
        name = p.name.lower()
        token_score = 0
        for token in tokens:
            if token in name_words:
                token_score += RULES["exact_token_points"]
            elif any(w.startswith(token) for w in name_words):
                token_score += RULES["prefix_points"]
            elif token in name:
                token_score += RULES["substring_points"]
            elif token in p.category.lower():
                token_score += RULES["category_points"]
        if token_score == 0:
            continue
        scored.append((token_score, p))
    scored.sort(key=lambda sp: (-sp[0], -sp[1].rating, sp[1].price, sp[1].name))
    return [p for _, p in scored]
'''
    elif variant == "substring_only":
        body = '''
    tokens = query.strip().lower().split()
    if not tokens:
        return []
    scored = []
    for p in catalog:
        if in_stock_only and p.stock <= 0:
            continue
        if max_price is not None and p.price > max_price:
            continue
        score = 0
        for token in tokens:
            if token in p.name.lower():
                score += RULES["substring_points"]
            elif token in p.category.lower():
                score += RULES["category_points"]
        if score == 0:
            continue
        if p.rating >= RULES["rating_threshold"]:
            score += RULES["rating_bonus"]
        if p.stock > 0:
            score += RULES["in_stock_bonus"]
        scored.append((score, p))
    scored.sort(key=lambda sp: (-sp[0], sp[1].price, sp[1].name))
    return [p for _, p in scored]
'''
    else:
        raise ValueError(variant)
    return f'''"""Ranked search feature for shopcore."""

RULES = {rules}


def ranked_search(catalog, query, in_stock_only=False, max_price=None):
{body}'''


def search_mutants(params):
    return {
        "alphabetical_only": (
            "Filters by substring match but sorts alphabetically, ignoring all scoring and bonuses.",
            _search_code(params, "alphabetical_only")),
        "ignores_filters_and_rating": (
            "Scores tokens correctly but ignores in_stock_only/max_price filters and the rating/stock bonuses.",
            _search_code(params, "ignores_filters_and_rating")),
        "substring_only": (
            "Treats exact and prefix name matches as plain substring matches and uses the wrong tie-break order.",
            _search_code(params, "substring_only")),
    }


def search_starter(params):
    return f'''"""Ranked search feature for shopcore - NOT YET IMPLEMENTED.

Implement ranked_search per instruction.md / TASK.md.
Scoring: exact {params["exact_token_points"]}, prefix {params["prefix_points"]},
substring {params["substring_points"]}, category {params["category_points"]};
rating bonus +{params["rating_bonus"]} at rating >= {params["rating_threshold"]};
in-stock bonus +{params["in_stock_bonus"]}.
"""


def ranked_search(catalog, query, in_stock_only=False, max_price=None):
    raise NotImplementedError("ranked_search is not implemented yet")
'''


def search_tests(params, heldout_seed):
    return f'''"""Feature tests for ranked search: boundaries + held-out randomised oracle cases."""
import random
import unittest

from shopcore.feature import ranked_search
from shopcore.models import Product

PARAMS = {params!r}
HELDOUT_SEED = {heldout_seed}


def score_of(p, tokens):
    words = p.name.lower().split()
    name = p.name.lower()
    token_score = 0
    for t in tokens:
        if t in words:
            token_score += PARAMS["exact_token_points"]
        elif any(w.startswith(t) for w in words):
            token_score += PARAMS["prefix_points"]
        elif t in name:
            token_score += PARAMS["substring_points"]
        elif t in p.category.lower():
            token_score += PARAMS["category_points"]
    if token_score == 0:
        return 0
    score = token_score
    if p.rating >= PARAMS["rating_threshold"]:
        score += PARAMS["rating_bonus"]
    if p.stock > 0:
        score += PARAMS["in_stock_bonus"]
    return score


def oracle(catalog, query, in_stock_only=False, max_price=None):
    tokens = query.strip().lower().split()
    if not tokens:
        return []
    scored = []
    for p in catalog:
        if in_stock_only and p.stock <= 0:
            continue
        if max_price is not None and p.price > max_price:
            continue
        s = score_of(p, tokens)
        if s > 0:
            scored.append((s, p))
    scored.sort(key=lambda sp: (-sp[0], -sp[1].rating, sp[1].price, sp[1].name))
    return [p.sku for _, p in scored]


def check(case, catalog, query, **kwargs):
    expected = oracle(catalog, query, **kwargs)
    got = [p.sku for p in ranked_search(catalog, query, **kwargs)]
    case.assertEqual(got, expected, f"query={{query!r}} kwargs={{kwargs}}")


def P(sku, name, category, price, stock=5, rating=4.0):
    return Product(sku, name, category, price, stock=stock, rating=rating)


class TestSearchBoundaries(unittest.TestCase):
    def setUp(self):
        self.catalog = [
            P("A", "Wireless Headphones", "electronics", 2999, stock=5, rating=4.5),
            P("B", "Headphone Case", "electronics", 499, stock=5, rating=4.0),
            P("C", "Steel Bottle", "home", 599, stock=0, rating=4.9),
            P("D", "Wireless Speaker", "electronics", 1499, stock=3, rating=4.5),
            P("E", "Cotton Shirt", "clothing", 799, stock=10, rating=3.5),
        ]

    def test_exact_beats_prefix_beats_substring(self):
        check(self, self.catalog, "headphones")
        check(self, self.catalog, "head")
        check(self, self.catalog, "phone")

    def test_category_match_and_multi_token(self):
        check(self, self.catalog, "electronics")
        check(self, self.catalog, "wireless speaker")

    def test_filters(self):
        check(self, self.catalog, "steel", in_stock_only=True)
        check(self, self.catalog, "wireless", max_price=2000)
        check(self, self.catalog, "wireless", max_price=1499)

    def test_rating_threshold_and_tiebreaks(self):
        check(self, self.catalog, "wireless")
        check(self, self.catalog, "electronics")

    def test_empty_and_no_match(self):
        check(self, self.catalog, "   ")
        check(self, self.catalog, "zzzz")


class TestSearchHeldOutRandomised(unittest.TestCase):
    def test_randomised_cases_match_oracle(self):
        rng = random.Random(HELDOUT_SEED)
        words = ["wireless", "steel", "cotton", "desk", "gel", "pro", "mini", "ultra"]
        nouns = ["Headphones", "Speaker", "Bottle", "Lamp", "Pen", "Shoes", "Shirt", "Case"]
        cats = ["electronics", "home", "clothing", "stationery"]
        for _ in range(50):
            catalog = []
            for i in range(rng.randint(3, 10)):
                catalog.append(P(f"S-{{i}}",
                                 f"{{rng.choice(words).title()}} {{rng.choice(nouns)}}",
                                 rng.choice(cats), rng.choice([199, 499, 799, 1499, 2999]),
                                 stock=rng.choice([0, 1, 5, 20]),
                                 rating=rng.choice([3.5, 4.0, 4.5, 4.9])))
            query = " ".join(rng.choice(words + nouns + cats).lower()
                             for _ in range(rng.randint(1, 2)))
            kwargs = {{}}
            if rng.random() < 0.4:
                kwargs["in_stock_only"] = True
            if rng.random() < 0.4:
                kwargs["max_price"] = rng.choice([500, 1500, 3000])
            check(self, catalog, query, **kwargs)


if __name__ == "__main__":
    unittest.main()
'''


# ----------------------------------------------------------------- loyalty

def loyalty_params(seed):
    r = _rng("loyalty", seed)
    return {
        "earn_per_100": r.choice([5, 10, 15]),
        "point_value": r.choice([0.5, 2.0]),
        "min_redeem_points": r.choice([50, 100, 200]),
        "max_redeem_percent": r.choice([10, 20, 30]),
    }


def loyalty_oracle(params, subtotal, points_balance, redeem_points=0):
    if subtotal < 0 or points_balance < 0 or redeem_points < 0:
        raise ValueError("amounts must be >= 0")
    if redeem_points > points_balance:
        raise ValueError("cannot redeem more points than balance")
    if 0 < redeem_points < params["min_redeem_points"]:
        raise ValueError("below minimum redemption")
    subtotal = _money(subtotal)
    max_value = subtotal * params["max_redeem_percent"] / 100.0
    points_used = min(redeem_points, math.floor(max_value / params["point_value"] + 1e-9))
    redeem_value = _money(points_used * params["point_value"])
    payable = _money(subtotal - redeem_value)
    points_earned = int(payable // 100) * params["earn_per_100"]
    return {"subtotal": subtotal, "redeem_value": redeem_value,
            "points_used": points_used, "payable": payable,
            "points_earned": points_earned,
            "new_balance": points_balance - points_used + points_earned}


def loyalty_example(params):
    result = loyalty_oracle(params, 2000.0, 500, params["min_redeem_points"])
    return {"subtotal": 2000.0, "points_balance": 500,
            "redeem_points": params["min_redeem_points"], **result}


def loyalty_task_md(params, ex):
    return f"""# Add loyalty points to shopcore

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
- Redemption minimum: redeeming 1..{params['min_redeem_points'] - 1} points raises `ValueError` (redeem 0, or at least {params['min_redeem_points']}).
- Each point is worth INR {params['point_value']}. Redemption value is capped at {params['max_redeem_percent']}% of the subtotal: `points_used` is the largest whole number of points whose value does not exceed that cap (and never more than requested).
- `payable = subtotal - redeem_value` (money rounded to 2dp).
- Earn: {params['earn_per_100']} points for each **full** INR 100 of the payable amount (after redemption). Partial hundreds earn nothing.
- `new_balance = points_balance - points_used + points_earned`.

## Worked example
subtotal=INR {ex['subtotal']:.2f}, balance={ex['points_balance']}, redeem={ex['redeem_points']}.
Result: redeem_value=INR {ex['redeem_value']:.2f}, points_used={ex['points_used']}, payable=INR {ex['payable']:.2f}, points_earned={ex['points_earned']}, new_balance={ex['new_balance']}.

## Acceptance criteria
- Rules hold for arbitrary subtotals, balances and redemption requests.
- Regression behaviour unchanged.
- Edge cases: redeem exactly at the minimum, redemption hitting the percent cap, payable just below/above a full-100 boundary, zero subtotal.
"""


def _loyalty_code(params, variant):
    rules = repr(params)
    if variant == "reference":
        body = '''
    if subtotal < 0 or points_balance < 0 or redeem_points < 0:
        raise ValueError("amounts must be >= 0")
    if redeem_points > points_balance:
        raise ValueError("cannot redeem more points than balance")
    if 0 < redeem_points < RULES["min_redeem_points"]:
        raise ValueError("below minimum redemption")
    subtotal = round_money(subtotal)
    max_value = subtotal * RULES["max_redeem_percent"] / 100.0
    points_used = min(redeem_points, int(max_value / RULES["point_value"] + 1e-9))
    redeem_value = round_money(points_used * RULES["point_value"])
    payable = round_money(subtotal - redeem_value)
    points_earned = int(payable // 100) * RULES["earn_per_100"]
    return LoyaltyResult(subtotal, redeem_value, points_used, payable,
                         points_earned, points_balance - points_used + points_earned)
'''
    elif variant == "ignores_min_and_max":
        body = '''
    if subtotal < 0 or points_balance < 0 or redeem_points < 0:
        raise ValueError("amounts must be >= 0")
    if redeem_points > points_balance:
        raise ValueError("cannot redeem more points than balance")
    subtotal = round_money(subtotal)
    points_used = redeem_points
    redeem_value = round_money(points_used * RULES["point_value"])
    payable = round_money(subtotal - redeem_value)
    points_earned = int(payable // 100) * RULES["earn_per_100"]
    return LoyaltyResult(subtotal, redeem_value, points_used, payable,
                         points_earned, points_balance - points_used + points_earned)
'''
    elif variant == "earns_on_pre_redemption":
        body = '''
    if subtotal < 0 or points_balance < 0 or redeem_points < 0:
        raise ValueError("amounts must be >= 0")
    if redeem_points > points_balance:
        raise ValueError("cannot redeem more points than balance")
    if 0 < redeem_points < RULES["min_redeem_points"]:
        raise ValueError("below minimum redemption")
    subtotal = round_money(subtotal)
    max_value = subtotal * RULES["max_redeem_percent"] / 100.0
    points_used = min(redeem_points, int(max_value / RULES["point_value"] + 1e-9))
    redeem_value = round_money(points_used * RULES["point_value"])
    payable = round_money(subtotal - redeem_value)
    points_earned = int(subtotal // 100) * RULES["earn_per_100"]
    return LoyaltyResult(subtotal, redeem_value, points_used, payable,
                         points_earned, points_balance - points_used + points_earned)
'''
    elif variant == "proportional_earn":
        body = '''
    if subtotal < 0 or points_balance < 0 or redeem_points < 0:
        raise ValueError("amounts must be >= 0")
    if redeem_points > points_balance:
        raise ValueError("cannot redeem more points than balance")
    if 0 < redeem_points < RULES["min_redeem_points"]:
        raise ValueError("below minimum redemption")
    subtotal = round_money(subtotal)
    max_value = subtotal * RULES["max_redeem_percent"] / 100.0
    points_used = min(redeem_points, int(max_value / RULES["point_value"] + 1e-9))
    redeem_value = round_money(points_used * RULES["point_value"])
    payable = round_money(subtotal - redeem_value)
    points_earned = round(payable / 100 * RULES["earn_per_100"])
    return LoyaltyResult(subtotal, redeem_value, points_used, payable,
                         points_earned, points_balance - points_used + points_earned)
'''
    else:
        raise ValueError(variant)
    return f'''"""Loyalty points feature for shopcore."""
from dataclasses import dataclass

from .models import round_money

RULES = {rules}


@dataclass
class LoyaltyResult:
    subtotal: float
    redeem_value: float
    points_used: int
    payable: float
    points_earned: int
    new_balance: int


def loyalty_checkout(subtotal, points_balance, redeem_points=0):
{body}'''


def loyalty_mutants(params):
    return {
        "ignores_min_and_max": (
            "Redeems every requested point, ignoring the minimum redemption and the percent-of-subtotal cap.",
            _loyalty_code(params, "ignores_min_and_max")),
        "earns_on_pre_redemption": (
            "Earns points on the pre-redemption subtotal instead of the payable amount.",
            _loyalty_code(params, "earns_on_pre_redemption")),
        "proportional_earn": (
            "Earns proportionally (rounded) instead of per full INR 100 of payable amount.",
            _loyalty_code(params, "proportional_earn")),
    }


def loyalty_starter(params):
    return f'''"""Loyalty points feature for shopcore - NOT YET IMPLEMENTED.

Implement loyalty_checkout per instruction.md / TASK.md.
Rules summary: earn {params["earn_per_100"]} pts per full INR 100 payable;
1 pt = INR {params["point_value"]}; minimum redemption
{params["min_redeem_points"]} pts; redemption capped at
{params["max_redeem_percent"]}% of subtotal.
"""
from dataclasses import dataclass

from .models import round_money  # noqa: F401


@dataclass
class LoyaltyResult:
    subtotal: float
    redeem_value: float
    points_used: int
    payable: float
    points_earned: int
    new_balance: int


def loyalty_checkout(subtotal, points_balance, redeem_points=0):
    raise NotImplementedError("loyalty_checkout is not implemented yet")
'''


def loyalty_tests(params, heldout_seed):
    return f'''"""Feature tests for loyalty points: boundaries + held-out randomised oracle cases."""
import math
import random
import unittest

from shopcore.feature import loyalty_checkout
from shopcore.models import round_money

PARAMS = {params!r}
HELDOUT_SEED = {heldout_seed}


def oracle(subtotal, balance, redeem):
    if redeem > balance or (0 < redeem < PARAMS["min_redeem_points"]):
        return "raise"
    subtotal = round_money(subtotal)
    max_value = subtotal * PARAMS["max_redeem_percent"] / 100.0
    used = min(redeem, math.floor(max_value / PARAMS["point_value"] + 1e-9))
    value = round_money(used * PARAMS["point_value"])
    payable = round_money(subtotal - value)
    earned = int(payable // 100) * PARAMS["earn_per_100"]
    return (subtotal, value, used, payable, earned, balance - used + earned)


def check(case, subtotal, balance, redeem):
    expected = oracle(subtotal, balance, redeem)
    if expected == "raise":
        with case.assertRaises(ValueError):
            loyalty_checkout(subtotal, balance, redeem)
        return
    r = loyalty_checkout(subtotal, balance, redeem)
    case.assertEqual((r.subtotal, r.redeem_value, r.points_used, r.payable,
                      r.points_earned, r.new_balance), expected,
                     f"subtotal={{subtotal}} balance={{balance}} redeem={{redeem}}")


class TestLoyaltyBoundaries(unittest.TestCase):
    def test_redeem_exactly_at_minimum(self):
        check(self, 2000.0, 500, PARAMS["min_redeem_points"])

    def test_redeem_below_minimum_raises(self):
        check(self, 2000.0, 500, PARAMS["min_redeem_points"] - 1)

    def test_redeem_more_than_balance_raises(self):
        check(self, 2000.0, 100, 200)

    def test_redemption_capped_by_percent(self):
        check(self, 1000.0, 5000, 5000)

    def test_earn_full_hundreds_only(self):
        check(self, 199.0, 0, 0)
        check(self, 200.0, 0, 0)
        check(self, 299.99, 0, 0)

    def test_earn_on_payable_after_redemption(self):
        check(self, 1000.0, 1000, PARAMS["min_redeem_points"])

    def test_zero_subtotal(self):
        check(self, 0.0, 100, 0)

    def test_negative_amounts_raise(self):
        with self.assertRaises(ValueError):
            loyalty_checkout(-1.0, 0, 0)


class TestLoyaltyHeldOutRandomised(unittest.TestCase):
    def test_randomised_cases_match_oracle(self):
        rng = random.Random(HELDOUT_SEED)
        for _ in range(60):
            subtotal = rng.choice([0, 99.5, 150, 499.99, 1000, 1750.25, 3000, 9999])
            balance = rng.choice([0, 40, 100, 250, 500, 2000])
            redeem = rng.choice([0, 10, PARAMS["min_redeem_points"], 300, 1000, balance])
            check(self, float(subtotal), balance, redeem)


if __name__ == "__main__":
    unittest.main()
'''


# ---------------------------------------------------------------- registry

def _search_example(params):
    # Build the examples with a local copy of the sample catalog data so
    # the generator does not need to import the generated package.
    # Primary query "e" matches as a substring in seven product names,
    # so the ordering is decided by bonuses and tie-breaks; the
    # secondary query shows exact-word and category matching.
    class P:
        def __init__(self, sku, name, category, price, stock, rating):
            self.sku, self.name, self.category = sku, name, category
            self.price, self.stock, self.rating = price, stock, rating
    catalog = [P(*row) for row in _EXAMPLE_CATALOG]

    def scored(query):
        skus = search_oracle(params, catalog, query)
        by_sku = {p.sku: p for p in catalog}
        tokens = query.strip().lower().split()
        return skus, [[sku, _search_score(params, by_sku[sku], tokens)] for sku in skus]

    skus, scores = scored("e")
    skus2, scores2 = scored("wireless electronics")
    return {"query": "e", "result_skus": skus, "result_scores": scores,
            "secondary_query": "wireless electronics",
            "secondary_result_skus": skus2, "secondary_result_scores": scores2}


ARCHETYPES = {
    "discount": {
        "params": discount_params,
        "title": lambda p: f"Discount code {p['code']} ({p['percent']}% off {p['eligible_category']})",
        "difficulty": "medium",
        "task_md": discount_task_md,
        "example": discount_example,
        "reference": lambda p: _discount_code(p, "reference"),
        "starter": discount_starter,
        "mutants": discount_mutants,
        "tests": discount_tests,
        "keywords": ["python", "discount", "cart", "pytest-style-unittest"],
    },
    "shipping_tax": {
        "params": shipping_params,
        "title": lambda p: "Checkout totals: shipping thresholds and regional tax",
        "difficulty": "hard",
        "task_md": shipping_task_md,
        "example": shipping_example,
        "reference": lambda p: _shipping_code(p, "reference"),
        "starter": shipping_starter,
        "mutants": shipping_mutants,
        "tests": shipping_tests,
        "keywords": ["python", "checkout", "shipping", "tax"],
    },
    "inventory": {
        "params": inventory_params,
        "title": lambda p: "Inventory reservation with per-customer cap",
        "difficulty": "medium",
        "task_md": inventory_task_md,
        "example": inventory_example,
        "reference": lambda p: _inventory_code(p, "reference"),
        "starter": inventory_starter,
        "mutants": inventory_mutants,
        "tests": inventory_tests,
        "keywords": ["python", "inventory", "reservation", "stock"],
    },
    "search_ranking": {
        "params": search_params,
        "title": lambda p: "Ranked product search with relevance scoring",
        "difficulty": "hard",
        "task_md": search_task_md,
        "example": _search_example,
        "reference": lambda p: _search_code(p, "reference"),
        "starter": search_starter,
        "mutants": search_mutants,
        "tests": search_tests,
        "keywords": ["python", "search", "ranking", "relevance"],
    },
    "loyalty": {
        "params": loyalty_params,
        "title": lambda p: "Loyalty points earn and redeem",
        "difficulty": "medium",
        "task_md": loyalty_task_md,
        "example": loyalty_example,
        "reference": lambda p: _loyalty_code(p, "reference"),
        "starter": loyalty_starter,
        "mutants": loyalty_mutants,
        "tests": loyalty_tests,
        "keywords": ["python", "loyalty", "points", "checkout"],
    },
}

SAMPLE_PLAN = [
    ("discount", 7),
    ("discount", 21),
    ("shipping_tax", 11),
    ("shipping_tax", 1),    # tax_on_shipping=True branch
    ("inventory", 5),        # atomic branch
    ("inventory", 1),        # partial-reservation branch
    ("search_ranking", 9),
    ("loyalty", 14),
]
