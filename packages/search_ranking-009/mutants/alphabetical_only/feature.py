"""Ranked search feature for shopcore."""

RULES = {'exact_token_points': 100, 'prefix_points': 50, 'substring_points': 25, 'category_points': 10, 'rating_threshold': 4.0, 'rating_bonus': 5, 'in_stock_bonus': 0}


def ranked_search(catalog, query, in_stock_only=False, max_price=None):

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
