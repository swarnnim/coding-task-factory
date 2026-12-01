"""Feature tests for ranked search: boundaries + held-out randomised oracle cases."""
import random
import unittest

from shopcore.feature import ranked_search
from shopcore.models import Product

PARAMS = {'exact_token_points': 100, 'prefix_points': 50, 'substring_points': 25, 'category_points': 10, 'rating_threshold': 4.0, 'rating_bonus': 5, 'in_stock_bonus': 0}
HELDOUT_SEED = 3041035222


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
    case.assertEqual(got, expected, f"query={query!r} kwargs={kwargs}")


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
                catalog.append(P(f"S-{i}",
                                 f"{rng.choice(words).title()} {rng.choice(nouns)}",
                                 rng.choice(cats), rng.choice([199, 499, 799, 1499, 2999]),
                                 stock=rng.choice([0, 1, 5, 20]),
                                 rating=rng.choice([3.5, 4.0, 4.5, 4.9])))
            query = " ".join(rng.choice(words + nouns + cats).lower()
                             for _ in range(rng.randint(1, 2)))
            kwargs = {}
            if rng.random() < 0.4:
                kwargs["in_stock_only"] = True
            if rng.random() < 0.4:
                kwargs["max_price"] = rng.choice([500, 1500, 3000])
            check(self, catalog, query, **kwargs)


if __name__ == "__main__":
    unittest.main()
