"""Core data models for shopcore."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    category: str
    price: float          # unit price in INR
    stock: int = 0
    rating: float = 0.0   # 0.0 - 5.0
    weight_kg: float = 0.5


def round_money(value):
    """Round to 2 decimal places (paise), the shop's money convention."""
    return round(value + 1e-9, 2)


SAMPLE_CATALOG = [
    Product("SKU-001", "Wireless Headphones", "electronics", 2999.0, stock=12, rating=4.5, weight_kg=0.4),
    Product("SKU-002", "Bluetooth Speaker", "electronics", 1499.0, stock=0, rating=4.2, weight_kg=0.8),
    Product("SKU-003", "Cotton T-Shirt", "clothing", 799.0, stock=40, rating=4.0, weight_kg=0.2),
    Product("SKU-004", "Running Shoes", "clothing", 2499.0, stock=8, rating=4.7, weight_kg=0.9),
    Product("SKU-005", "Steel Water Bottle", "home", 599.0, stock=25, rating=4.3, weight_kg=0.3),
    Product("SKU-006", "Desk Lamp", "home", 1199.0, stock=5, rating=3.9, weight_kg=1.2),
    Product("SKU-007", "Notebook Pack", "stationery", 349.0, stock=100, rating=4.8, weight_kg=0.6),
    Product("SKU-008", "Gel Pen Set", "stationery", 199.0, stock=60, rating=4.1, weight_kg=0.1),
]
