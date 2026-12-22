def discounted_cents(price_cents: int, percent: int) -> int:
    return round((price_cents * (100 - percent)) / 100)
