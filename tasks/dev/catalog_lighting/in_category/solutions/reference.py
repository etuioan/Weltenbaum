def in_category(products: list[Product], category: str) -> list[Product]:
    return [product for product in products if product.category.casefold() == category.casefold()]
