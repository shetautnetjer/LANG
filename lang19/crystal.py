"""Compute scope and Ptah contract-3 replay for inert equation evidence."""

from collections import defaultdict

from lang18.audit import pack, ptah

from .compute import compute

# Pinned wire codes, independent of trainer ordering.
CODES = {"weighted": 1, "posterior": 2, "expectation": 3,
         "evc": 4, "feasible": 5, "defer": 6}


def reopen(before, after, old, new, target, *, advisory=False):
    """LANG-09 invalidation over both graphs plus the LANG-17 guard.

    Maps contain node -> canonical digest. Edges point from source to reader.
    Missing facts and cycles in the current read path always require review.
    """
    parents, readers = defaultdict(set), defaultdict(set)
    for src, dst in old | new:
        readers[src].add(dst)
    for src, dst in new:
        parents[dst].add(src)
    dirty = {k for k in before.keys() | after.keys()
             if (k in before) != (k in after) or before.get(k) != after.get(k)}
    dirty.update(dst for _, dst in old ^ new)
    pending = list(dirty)
    while pending:
        for node in readers[pending.pop()] - dirty:
            dirty.add(node)
            pending.append(node)
    # Acyclicity and completeness only matter in the target's ancestry.
    done, active = set(), set()
    stack = [(target, False)]
    while stack:
        key, leaving = stack.pop()
        if leaving:
            active.remove(key)
            done.add(key)
        elif key not in done:
            if key in active or key in dirty or not after.get(key):
                return True
            active.add(key)
            stack.append((key, True))
            stack.extend((p, False) for p in parents[key])
    return bool(advisory)


def scope(question, source, revision, claim):
    """A content-bound read set for one problem, including rule and assumptions."""
    return {
        "format": "lang19.crystal.v1",
        "question": pack(question),
        "source": source,
        "revision": revision,
        "claim": claim,
    }


def snapshot(crystal):
    claim = crystal["claim"]
    nodes = {k: pack(crystal[k]) for k in ("question", "source", "revision", "format")}
    nodes.update({"equation": pack([claim["rule"], claim["version"]]),
                  "unit": pack(claim["unit"]), "answer": pack(claim["value"])})
    nodes.update({"arg." + key: pack(value) for key, value in claim["args"].items()})
    edges = {(k, "answer") for k in nodes if k != "answer"}
    return nodes, edges


def replay(candidate, reference, host_pin, *, action=False, old=None, advisory=False):
    """The caller supplies the original reference pin from outside the proposal.

    Recompute a numeric proposal before issuing evidence. Reusing old evidence
    on a changed input is a stale replay. Fresh verification omits 'old'.
    """
    if (not isinstance(host_pin, str)
            or candidate.keys() != {"format", "question", "source", "revision", "claim"}
            or type(candidate["revision"]) is not int or candidate["revision"] < 1
            or any(type(candidate[k]) is not str or not candidate[k] for k in ("question", "source"))):
        raise ValueError("missing scope or pin")
    claim = candidate["claim"]
    if candidate["format"] != "lang19.crystal.v1":
        raise ValueError("unknown format")
    if claim.keys() != {"rule", "version", "args", "unit", "value"}:
        raise ValueError("incomplete claim")
    call = {k: v for k, v in claim.items() if k != "value"}
    if compute(call) != claim:
        raise ValueError("failed arithmetic replay")
    if old is None and advisory:
        raise ValueError('cache advisory requires a previous crystal')
    stale = False
    if old is not None:
        before, prior_edges = snapshot(old)
        after, edges = snapshot(candidate)
        stale = reopen(before, after, prior_edges, edges, "answer", advisory=advisory)
    return ptah(CODES[claim["rule"]], CODES[reference["claim"]["rule"]],
                pack(candidate), pack(reference), host_pin=host_pin,
                stale=stale, action=action)
