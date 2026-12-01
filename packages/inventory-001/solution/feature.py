"""Inventory reservation feature for shopcore."""
from dataclasses import dataclass

RULES = {'max_per_customer': 5, 'atomic': False}


@dataclass
class ReservationResult:
    reserved: dict
    rejected: dict
    total_reserved: int
    complete: bool


def reserve_items(requests, stock, already_reserved=0):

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
