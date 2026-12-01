"""Inventory reservation feature for shopcore - NOT YET IMPLEMENTED.

Implement reserve_items per instruction.md / TASK.md.
Rules summary: per-customer cap 8 units
(including already_reserved), never exceed stock, atomic (all-or-nothing).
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
