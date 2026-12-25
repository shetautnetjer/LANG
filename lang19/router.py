"""Rank equation intents using only question text. Scores are not probabilities."""

import hashlib
import json
import math
import re
import sys
from pathlib import Path
from random import Random

EXAMPLES = Path(__file__).with_name("examples.txt")
CUES = {
    "weighted": (
        "weight importance relative influence contribut combin blend pool "
        "overall aggreg credit quantit group size different normaliz "
        "reliab share proportion volume count grade rate averag mean"
    ),
    "posterior": (
        "posterior prior prevalence false sensit specif alarm detect evidence "
        "positiv flag condit likelihood infer update bayes given observ base "
        "class true actually genuine hit belief diagnos alert"
    ),
    "expectation": (
        "expect payoff probabil distribution outcome chanc random lottery "
        "scenario possible risk long run prize draw gamble likely averag "
        "mean odds state event play frequenc payout"
    ),
    "evc": (
        "improv extra marginal net further worth incremental additional "
        "another stop comput gain current more subtract retry deliberat "
        "second overhead refin now after charge information check"
    ),
    "feasible": (
        "best high most greatest larg maximi feasible afford budget limit "
        "under constraint cap fit subject ceiling within select choos allowable "
        "exceed option pick admissible available"
    ),
    "defer": (
        "missing unspecified unknown lack without ambigu unclear conflict "
        "incompatib undefined omit incomplete absent unavailable neither "
        "unstated forget forgot impossible insuf absent no not never"
    ),
}
LABELS = tuple(CUES)


def tokens(q):
    return set(re.findall("[a-z]+", q.lower())) - set(
        "a the it that these this an or for in of by how to what is on and "
        "from at each as are with which do if per can i be my we".split()
    )


def corpus():
    lines = EXAMPLES.read_text().splitlines()
    rows = []
    for i, label in enumerate(LABELS):
        block = lines[13 * i:13 * i + 13]
        if len(block) != 13 or block[0] != label:
            raise ValueError(label)
        rows.extend((q, label) for q in block[1:])
    return rows


def features(q, examples):
    words = tokens(q)
    counts, nearest, supports = [], [], []
    for label in LABELS:
        counts.append(sum(w.startswith(tuple(CUES[label].split())) for w in words))
        similarities = sorted(
            (len(words & t) / math.sqrt(max(1, len(words) * len(t)))
             for t in examples[label] if t != words), reverse=True
        )
        nearest.append(similarities[0])
        supports.append(sum(similarities[:3]) / 3)
    missing = min(1, counts[-1])
    rows = []
    for i, label in enumerate(LABELS):
        abstain = int(label == "defer")
        c, n, s = counts[i], nearest[i], supports[i]
        other = max(counts[:i] + counts[i + 1:])
        rows.append([min(c, 5) / 5, n, s, (c - other) / 5,
                     n - max(nearest[:i] + nearest[i + 1:]),
                     abstain, missing, abstain * missing])
    return rows, counts, nearest


def index(rows):
    return {k: [tokens(q) for q, y in rows if y == k] for k in LABELS}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source():
    return {"router": digest(__file__), "examples": digest(EXAMPLES)}


def train(folder):
    from boros import Sequential, optim

    folder.mkdir(exist_ok=False)
    seed = 19031
    rows = corpus()
    lookup = index(rows)
    pairs = []
    for q, gold in rows:
        for label, x in zip(LABELS, features(q, lookup)[0], strict=True):
            pairs.append((x, [float(label == gold)]))
    Random(seed).shuffle(pairs)
    xs, ys = map(list, zip(*pairs))

    def save(net, name):
        path = str(folder / name)
        net.save(path)
        return Sequential.load(path)

    def fit(net):
        return net.fit(xs, ys, epochs=12, batch_size=24)

    net = save(Sequential(8, 12, 1, seed=seed,
                          optimizer=optim.SGD(lr=0.025, momentum=0.6)), "init.ck")
    mid = save(fit(net), "mid.ck")
    final = save(fit(mid), "final.ck")
    resumed = fit(Sequential.load(str(folder / "mid.ck")))
    if not final.verify(xs, ys, expanded=True) or resumed.state_bytes != final.state_bytes:
        raise RuntimeError("checkpoint validation failed")
    frozen = dict(source(), seed=seed, pairs=len(xs), epochs=24, resumed=True,
                  checkpoints={p.name: digest(p) for p in folder.glob("*.ck")})
    (folder / "freeze.json").write_text(json.dumps(frozen, sort_keys=True))
    print(frozen)


def predict(folder, questions):
    from boros import Sequential

    freeze = json.loads((folder / "freeze.json").read_text())
    if any(freeze[k] != v for k, v in source().items()):
        raise ValueError("training source drift")
    path = folder / "final.ck"
    if digest(path) != freeze["checkpoints"]["final.ck"]:
        raise ValueError("model drift")
    net = Sequential.load(str(path))
    train_rows = corpus()
    lookup = index(train_rows)
    data = [features(q, lookup) for q in questions]
    scores = [row[0] for row in net.predict([x for xs, _, _ in data for x in xs])]
    if len(scores) != len(data) * len(LABELS) or not all(map(math.isfinite, scores)):
        raise ValueError("invalid scores")

    def best(values):
        return LABELS[max(range(len(LABELS)), key=values.__getitem__)]

    for i, (_, counts, nearest) in enumerate(data):
        ranking = scores[6*i:6*i+6]
        yield dict(boros=best(ranking), cues=best(counts), nearest=best(nearest),
                   scores=ranking)


if __name__ == "__main__":
    train(Path(sys.argv[1]))
