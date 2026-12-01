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
