def variant_key(product: Product) -> str:
    return ".".join([*product.name.split(), product.size]).lower()
