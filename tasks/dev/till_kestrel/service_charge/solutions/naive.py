def with_service_charge_cents(subtotal: int, percent: int) -> int:
    return round((subtotal * (100 + percent)) / 100)
