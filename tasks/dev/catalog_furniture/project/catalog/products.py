from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    name: str
    category: str
    size: str


def matches(product: Product, term: str) -> bool:
    return term.casefold() in product.name.casefold()
