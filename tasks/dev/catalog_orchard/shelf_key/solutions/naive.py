def shelf_key(product: Product) -> str:
    return "-".join([product.category, *product.name.split()]).lower()
