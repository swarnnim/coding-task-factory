"""Ranked search feature for shopcore."""

RULES = {'exact_token_points': 100, 'prefix_points': 50, 'substring_points': 25, 'category_points': 10, 'rating_threshold': 4.0, 'rating_bonus': 5, 'in_stock_bonus': 0}


def ranked_search(catalog, query, in_stock_only=False, max_price=None):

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
