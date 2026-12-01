"""Feature tests for inventory reservation: boundaries + held-out randomised oracle cases."""
import random
import unittest

from shopcore.feature import reserve_items

PARAMS = {'max_per_customer': 5, 'atomic': False}
HELDOUT_SEED = 1721925302


def oracle(requests, stock, already_reserved):
    allowance = max(0, PARAMS["max_per_customer"] - already_reserved)
    reserved, rejected = {}, {}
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
                     f"requests={requests} stock={stock} already={already}")


class TestReservationBoundaries(unittest.TestCase):
    def test_exactly_at_stock(self):
        check(self, {"A": 3}, {"A": 3})

    def test_one_over_stock(self):
        check(self, {"A": 4}, {"A": 3})

    def test_exactly_at_customer_cap(self):
        check(self, {"A": PARAMS["max_per_customer"]}, {"A": 100})

    def test_one_over_customer_cap(self):
        check(self, {"A": PARAMS["max_per_customer"] + 1}, {"A": 100})

    def test_already_reserved_counts_towards_cap(self):
        check(self, {"A": 2}, {"A": 100}, already=PARAMS["max_per_customer"] - 1)

    def test_already_at_cap_reserves_nothing(self):
        check(self, {"A": 1}, {"A": 100}, already=PARAMS["max_per_customer"])

    def test_unknown_sku_has_no_stock(self):
        check(self, {"ZZZ": 1}, {"A": 5})

    def test_multi_sku_allocation_order(self):
        check(self, {"B": 4, "A": 4}, {"A": 10, "B": 10})

    def test_non_positive_qty_raises(self):
        with self.assertRaises(ValueError):
            reserve_items({"A": 0}, {"A": 5})


class TestReservationHeldOutRandomised(unittest.TestCase):
    def test_randomised_cases_match_oracle(self):
        rng = random.Random(HELDOUT_SEED)
        skus = ["A", "B", "C", "D"]
        for _ in range(60):
            chosen = rng.sample(skus, rng.randint(1, 4))
            requests = {s: rng.randint(1, 12) for s in chosen}
            stock = {s: rng.randint(0, 12) for s in skus if rng.random() < 0.85}
            check(self, requests, stock, already=rng.randint(0, PARAMS["max_per_customer"] + 2))


if __name__ == "__main__":
    unittest.main()
