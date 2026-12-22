def with_service_charge_cents(subtotal: int, percent: int) -> int:
    return -(-(subtotal * (100 + percent)) // 100)
