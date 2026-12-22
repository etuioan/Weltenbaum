def variant_key(product: Product) -> str:
    return "_".join([*product.name.split(), product.size]).upper()
