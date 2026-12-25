"""One-shot adapter. The host controls the reference and pin, never the request."""

import json
import sys

from .compute import compute, unique
from .crystal import replay, scope


def read(stream):
    data = stream.read(16385)
    if len(data) > 16384:
        raise ValueError("oversize")
    return json.loads(data, object_pairs_hook=unique)


def check(request, oracle, pin):
    for message in (request, oracle):
        if (type(message) is not dict
                or message.keys() != {"question", "source", "revision", "claim"}
                or type(message["question"]) is not str or not message["question"].strip()
                or type(message["claim"]) is not dict):
            raise ValueError("bad envelope")
    expected = scope(**oracle)
    candidate = scope(**dict(request, claim=compute(request["claim"])))
    report = replay(candidate, expected, pin)
    return dict(crystal=candidate if report["receipt"] else None, audit=report)


def main():
    try:
        path, pin = sys.argv[1:]
        with open(path, "rb") as f:
            oracle = read(f)
        result = check(read(sys.stdin.buffer), oracle, pin)
        print(json.dumps(result, sort_keys=True))
        return 0 if result["crystal"] else 2
    except (ValueError, RecursionError, TypeError, OSError, KeyError):
        print(json.dumps(dict(crystal=None, error="invalid request or evidence")))
        return 2


if __name__ == "__main__":
    sys.exit(main())
