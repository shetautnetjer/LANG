"""Line workers with one task index and four signed integer arguments per request."""

import json
import sys
from pathlib import Path

from .dialect import parse
from .native import Native


def serve(mode, path):
    programs = json.loads(path.read_text(encoding="utf-8"))
    native = None
    if mode == "host":
        plans = list(map(parse, programs))
    elif mode == "ptah":
        native = Native(programs)
    else:
        raise ValueError(mode)
    try:
        for line in sys.stdin:
            fields = line.split()
            if len(fields) != 5:
                raise ValueError("malformed worker request")
            i, *args = map(int, fields)
            if not 0 <= i < len(programs):
                raise ValueError("invalid task index")
            if native is None:
                value = plans[i].run(args)
            else:
                value = native.run(i, args)["value"]
            print("null" if value is None else value, flush=True)
    finally:
        if native is not None:
            native.close()


if __name__ == "__main__":
    serve(sys.argv[1], Path(sys.argv[2]))
