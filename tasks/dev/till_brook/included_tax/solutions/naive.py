def included_tax_cents(gross_cents: int, tax_percent: int) -> int:
    return round((gross_cents * tax_percent) / (100 + tax_percent))
