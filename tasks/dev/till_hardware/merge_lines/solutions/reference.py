def merge_lines(lines: list[Line]) -> list[Line]:
    quantities: dict[Item, int] = {}
    for line in lines:
        quantities[line.item] = quantities.get(line.item, 0) + line.quantity
    return [Line(item, quantity) for item, quantity in quantities.items()]
