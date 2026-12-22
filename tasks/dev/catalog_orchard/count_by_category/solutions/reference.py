def count_by_category(products: list[Product]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for product in products:
        counts[product.category] = counts.get(product.category, 0) + 1
    return counts
