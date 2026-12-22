from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    sku: str
    unit_price_cents: int


@dataclass(frozen=True)
class Line:
    item: Item
    quantity: int


def subtotal_cents(lines: list[Line]) -> int:
    return sum(line.item.unit_price_cents * line.quantity for line in lines)
