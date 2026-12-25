"""Bounded Linux pipe framing for the one-request/one-response worker protocol."""
import json
import os
import select
import subprocess
from time import monotonic, perf_counter_ns

MAX_RECORD = 1 << 20


def stop_worker(proc):
    if proc.poll() is None:
        proc.kill()
    proc.wait(timeout=5)


def exchange_record(proc, packet, timeout=10):
    start = perf_counter_ns()
    deadline = monotonic() + timeout
    raw = bytearray()
    try:
        proc.stdin.write(packet)
        proc.stdin.flush()
        while True:
            remaining = deadline - monotonic()
            if remaining <= 0 or not select.select([proc.stdout], [], [], remaining)[0]:
                raise TimeoutError("stalled worker")
            chunk = os.read(proc.stdout.fileno(), 4096)
            if not chunk:
                raise RuntimeError("worker exited before complete response")
            raw.extend(chunk)
            if len(raw) > MAX_RECORD:
                raise ValueError("worker response limit")
            if b"\n" in raw:
                if raw.count(b"\n") != 1 or raw[-1] != 10:
                    raise ValueError("unexpected additional worker response")
                elapsed = perf_counter_ns() - start
                return json.loads(raw), elapsed
    except (OSError, ValueError, RuntimeError, TimeoutError):
        stop_worker(proc)
        raise

def finish_worker(proc, timeout=5):
    deadline = monotonic() + timeout
    try:
        proc.stdin.close()
        if not select.select([proc.stdout], [], [], timeout)[0]:
            raise TimeoutError("worker did not close output")
        if os.read(proc.stdout.fileno(), 1):
            raise ValueError("unexpected additional worker response")
        if proc.wait(timeout=max(0.001, deadline - monotonic())):
            raise RuntimeError("worker failed")
    except (OSError, ValueError, RuntimeError, TimeoutError, subprocess.TimeoutExpired):
        stop_worker(proc)
        raise
