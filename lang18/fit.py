import hashlib
import json
import sys
from pathlib import Path
from random import Random

from boros import Sequential, optim

from cases import features, test_sources, training, truth

if not __debug__:
    raise RuntimeError("Research checks require assertions enabled")

dest = Path(sys.argv[1])
dest.mkdir(exist_ok=False)
train = training(18030, 480)
gate = [s for s in training(18031, 500) if s not in train][:120]
test = list(test_sources())
# Exclude exact holdout sources from all training and calibration.
train = [s for s in train if s not in test]
gate = [s for s in gate if s not in test]
assert not set(train) & set(gate) and len(test) == len(set(test))


def label(src):
    return int(not all(truth(src)))


X = [features(s) for s in train]
Y = [[float(label(s))] for s in train]


def save(m, key):
    path = str(dest / (key + ".ck"))
    m.save(path)
    return Sequential.load(path)


net = save(
    Sequential(6, 12, 1, seed=18030, optimizer=optim.SGD(lr=0.025, momentum=0.6)),
    "genesis",
)


def fit(m):
    return m.fit(X, Y, epochs=12, batch_size=24)


mid = save(fit(net), "mid")
final = save(fit(mid), "final")
assert final.verify(X, Y, expanded=True)
assert final.state_bytes == fit(Sequential.load(str(dest / "mid.ck"))).state_bytes


def scores(xs):
    return [row[0] for row in final.predict([features(s) for s in xs])]


threshold = sorted(scores(gate), reverse=True)[len(gate) // 2 - 1]


def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()


frozen = {
    "train": len(train),
    "gate": len(gate),
    "epochs": 24,
    "verified": True,
    "resumed": True,
    "seed": 18030,
    "threshold": threshold,
    "weights": hashlib.sha256((dest / "final.ck").read_bytes()).hexdigest(),
    "splits": [[digest(s) for s in group] for group in (train, gate, test)],
}
(dest / "freeze.json").write_text(json.dumps(frozen, indent=2))
print({k: v for k, v in frozen.items() if k != "splits"})
s = scores(test)
truths = list(map(label, test))
budget = len(test) // 2


def report(ranking):
    ids = sorted(range(len(test)), key=lambda i: -ranking[i])[:budget]
    return {
        "ids": ids,
        "misses": sum(truths[i] for i in range(len(test)) if i not in ids),
    }


result = {
    "faults": sum(truths),
    "budget": budget,
    "boros": report(s),
    "fixed": report([features(x)[4] * 2 + features(x)[1] for x in test]),
    "random": report(Random(18032).sample(range(len(test)), len(test))),
    "online_calls": sum(x >= threshold for x in s),
    "online_misses": sum(y for x, y in zip(s, truths) if x < threshold),
    "scores": s,
}
(dest / "rank.json").write_text(json.dumps(result, indent=2))
print(result)
