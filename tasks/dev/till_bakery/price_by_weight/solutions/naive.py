def price_by_weight_cents(cents_per_kilogram: int, grams: int) -> int:
    return round((cents_per_kilogram * grams) / 1000)
