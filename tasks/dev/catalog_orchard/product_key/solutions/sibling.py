def product_key(name: str) -> str:
    return "_".join(name.split()).upper()
