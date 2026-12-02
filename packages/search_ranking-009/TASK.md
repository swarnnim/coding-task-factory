# Add ranked search to shopcore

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
- token equals a word in the product name: **+100**
- else a name word starts with the token: **+50**
- else the token appears inside the name: **+25**
- else the token appears inside the category: **+10**
- else +0

A product is included only if its token score is > 0. Included
products then get bonuses:
- rating >= 4.0: **+5**
- stock > 0: **+0**

## Filters (applied before scoring)
- `in_stock_only=True`: exclude products with stock <= 0.
- `max_price`: exclude products with price > max_price.

## Ordering
Score descending, then rating descending, then price ascending, then name ascending.

## Worked example
Query "e" on the sample catalog: the token matches as a substring in seven product names (not in "Cotton T-Shirt"), so every match starts from the substring points and the ordering is decided by the rating/in-stock bonuses and the tie-breaks. It returns, in order: SKU-007 (score 30), SKU-004 (score 30), SKU-001 (score 30), SKU-005 (score 30), SKU-002 (score 30), SKU-008 (score 30), SKU-006 (score 25).

Second example: query "wireless electronics" returns SKU-001 (score 115), SKU-002 (score 15) — SKU-001 matches "wireless" as an exact name word and "electronics" as a category; SKU-002 matches only the category.

## Acceptance criteria
- Ranking, bonuses, filters and tie-breaks hold for arbitrary catalogs and queries.
- Regression behaviour of base search unchanged.
- Edge cases: empty query, multi-token queries, exact vs prefix vs substring matches, rating exactly at the threshold, price exactly at max_price.
