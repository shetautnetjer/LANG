"""Publish an immutable JSON result only after its complete write."""
import json
import os
import tempfile
from pathlib import Path


def write_json_once(destination, value, *, sort_keys=True):
    destination = Path(destination)
    pending = None
    try:
        with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=destination.parent,
                prefix=f".{destination.name}.", suffix=".tmp", delete=False) as stream:
            pending = Path(stream.name)
            json.dump(value, stream, sort_keys=sort_keys)
            stream.flush()
            os.fsync(stream.fileno())
        # Same directory, atomic no-replace; existing locks are never overwritten.
        os.link(pending, destination)
    finally:
        if pending is not None:
            pending.unlink()
