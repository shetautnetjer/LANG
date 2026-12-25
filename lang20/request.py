"""Shared text request parser, also embedded in the isolated Python worker."""
def parse_request(line, count):
    fields = line.split()
    if len(fields) != 5:
        raise ValueError("malformed worker request")
    i, *args = map(int, fields)
    if not 0 <= i < count:
        raise ValueError("invalid task index")
    if any(not -(2**63) <= x < 2**63 for x in args):
        raise ValueError("argument outside i64")
    return i, args
