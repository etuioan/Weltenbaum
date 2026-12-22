def price_per_piece_cents(pack_cents: int, pieces: int) -> int:
    return -(-pack_cents // pieces)
