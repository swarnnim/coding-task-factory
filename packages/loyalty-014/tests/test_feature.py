"""Feature tests for loyalty points: boundaries + held-out randomised oracle cases."""
import math
import random
import unittest

from shopcore.feature import loyalty_checkout
from shopcore.models import round_money

PARAMS = {'earn_per_100': 15, 'point_value': 2.0, 'min_redeem_points': 50, 'max_redeem_percent': 30}
HELDOUT_SEED = 1430639668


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
                     f"subtotal={subtotal} balance={balance} redeem={redeem}")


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
