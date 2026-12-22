"""Explore all read paths by branching at the first unknown input."""
from itertools import product
from pathlib import Path
import json
import unseen


class NeedInput(Exception):
    pass


def verify(domain, j, expected):
    observed = set()
    results = set()
    assignment = {}

    def read(k):
        assert type(k) is int and k in range(10)
        observed.add(k)
        if k not in assignment:
            raise NeedInput(k)
        return assignment[k]

    def explore():
        try:
            result = unseen.output(domain, j, read)
        except NeedInput as need:
            k, = need.args
        else:
            assert type(result) is int
            results.add(result)
            return 1
        leaves = 0
        for val in range(10):
            assignment[k] = val
            leaves += explore()
        del assignment[k]
        return leaves

    paths = explore()
    assert len(results) >= 2
    assert expected == sorted(observed)
    return paths


if __name__ == '__main__':
    truth = json.loads(Path(__file__).with_name('truth.json').read_text())
    assert set(truth) == {'u', 'v'}
    for domain, outputs in truth.items():
        assert len(outputs) == 6
        for j, expected in enumerate(outputs):
            verify(domain, j, expected)
        for values in product((0, 9), repeat=10):
            read = values.__getitem__
            expected = [unseen.output(domain, j, read) for j in range(6)]
            assert unseen.evaluate(domain, read) == expected
    print("PASS: all 12 read sets are exact, all outputs are nonconstant integers and both interfaces agree on all binary corners.")
