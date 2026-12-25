"""Shared canonical decimal request parser, also embedded in the isolated Python worker."""
import re


def parse_request(line, count):
    fields = line.split()
    if (not line.isascii() or len(fields) != 5 or
            any(re.fullmatch(r"0|-?[1-9][0-9]*", field) is None or len(field) > 20
                for field in fields)):
        raise ValueError("malformed worker request")
    i, *args = map(int, fields)
    if not 0 <= i < count:
        raise ValueError("invalid task index")
    if any(not -(2**63) <= x < 2**63 for x in args):
        raise ValueError("argument outside i64")
    return i, args
