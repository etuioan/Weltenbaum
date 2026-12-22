def shelf_key(product: Product) -> str:
    return "_".join([product.category, *product.name.split()]).upper()
