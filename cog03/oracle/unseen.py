"""Two small independent batch calculators."""


def _print_shop(j, read):
    # Pairs of name badges.
    if j == 0:
        return 2 * read(4)
    # Shipping cartons for single and double packs.
    if j == 1:
        return (read(1) + 2 * read(7) + 3) // 4
    # Insert count depends on the binding option.
    if j == 2:
        if read(9) >= 6:
            return read(0) + read(5)
        return read(8)
    # Bulk colour jobs need a second pass.
    if j == 3:
        return int(read(2) * read(0) >= 24)
    # Net stock change, recorded in complete pairs.
    if j == 4:
        opening = read(3)
        closing = opening + read(6)
        return (closing - opening) // 2
    # An oversized run with a short colour queue can use the spare press.
    if j == 5:
        load = read(0) + read(7)
        if load >= 14 and read(2) <= 2:
            return max(0, load - read(5))
        return (load + read(6) + 2) // 3
    raise IndexError(j)


def _harvest(j, read):
    # Assemble mixed baskets from three varieties.
    if j == 0:
        return min(read(2), read(3), read(9))
    # A shift covering a long route earns one extra slot.
    if j == 1:
        return int(read(4) > 4)
    # During poor weather, use the sheltered stall only with enough helpers.
    if j == 2:
        if read(6) < 7:
            return 3 * read(1)
        if read(5) < 2:
            return 0
        return min(read(8), 2 * read(0))
    # Divide the new harvest into five equal lots after returning the reserve.
    if j == 3:
        reserve = read(7)
        pooled = reserve + read(2) * read(1)
        return (pooled - reserve) // 5
    # Where possible, fill demand first from fresh fruit, then from preserves.
    if j == 4:
        shortage = read(8) - read(3)
        if shortage <= 0:
            return 0
        return min(shortage, read(9))
    # Round up the number of trips for a variable crew.
    if j == 5:
        capacity = 1 + read(5)
        return (read(0) + read(4) + capacity - 1) // capacity
    raise IndexError(j)


def output(domain, j, read):
    if domain == 'u':
        return _print_shop(j, read)
    if domain == 'v':
        return _harvest(j, read)
    raise ValueError(domain)


def evaluate(domain, read):
    return [output(domain, j, read) for j in range(6)]
