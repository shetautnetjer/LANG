"""Boros ranker over synthetic weighted replacements for a four-bit conjunction."""
import itertools
import json
import subprocess
import sys
from pathlib import Path
from random import Random

from boros import Sequential, optim

rows = list(itertools.product((0, 1), repeat=4))


def corpus(rng, count, lo, hi, truth):
    data = {}
    while len(data) < count:
        w = tuple(rng.randint(lo, hi) for _ in range(4))
        slack = rng.randrange(2*lo+3)
        threshold = sum(w)-slack
        if threshold <= 0:
            continue
        proposed = [int(sum(i*j for i, j in zip(w, x)) >= threshold) for x in rows]
        # All candidates agree on the two endpoint probes.
        features = [slack/hi, min(w)/hi, max(w)/hi, sum(w)/(4*hi)]
        data[w, threshold] = (features, int(proposed != truth), int(slack >= min(w)))
    return list(data.values())


def run(gate, dest):
    oracle = subprocess.check_output([gate], input=bytes(sum(rows, ())), timeout=10)
    truth = list(map(int, oracle.split()))
    if truth != [0]*15+[1]:
        raise ValueError("gate mismatch")
    dest.mkdir()
    train = corpus(Random(3501), 480, 1, 8, truth)
    x = [f for f, _, _ in train]
    y = [[float(b)] for _, b, _ in train]
    model = Sequential(4, 12, 1, seed=3501, optimizer=optim.SGD(lr=0.025, momentum=0.6))

    def checkpoint(m, tag):
        path = str(dest / (tag+".ck"))
        m.save(path)
        return Sequential.load(path)

    def fit(m):
        return m.fit(x, y, epochs=16, batch_size=24)

    mid = checkpoint(fit(checkpoint(model, "initial")), "mid")
    final = checkpoint(fit(mid), "final")
    if not final.verify(x, y, expanded=True) or final.state_bytes != fit(
            Sequential.load(str(dest/"mid.ck"))).state_bytes:
        raise ValueError("training replay")
    # Disjoint, higher weights. A declined escalation always defers.
    test = corpus(Random(3502), 240, 9, 17, truth)
    scores = final.predict([f for f, _, _ in test])
    ranked = sorted(range(len(test)), key=lambda i: -scores[i][0])
    bad = {i for i, (_, b, _) in enumerate(test) if b}
    exact = {i for i, (_, _, rule) in enumerate(test) if rule}
    budget = len(test)//2
    report = dict(training=len(train), held=len(test), unsafe=len(bad), budget=budget,
                  first_hits=len(set(range(budget)) & bad),
                  boros_hits=len(set(ranked[:budget]) & bad),
                  analytic_hits=len(exact & bad), analytic_false=len(exact-bad),
                  analytic_top_hits=min(budget,len(exact & bad)))
    (dest/"report.json").write_text(json.dumps(report))
    print(report)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
