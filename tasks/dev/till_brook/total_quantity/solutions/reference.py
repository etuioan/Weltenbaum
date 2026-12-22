def total_quantity(lines: list[Line]) -> int:
    return sum(line.quantity for line in lines)
