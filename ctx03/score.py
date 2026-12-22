"""Replay the six transcripts. --measure counts only returned protocol text."""

import json, sys
from pathlib import Path
from trial import dataset, event, packet

logs = json.loads(Path(__file__).with_name("events.json").read_text())
assert len(logs) == 6
if "--measure" in sys.argv:
    import tiktoken

    enc = tiktoken.get_encoding("o200k_base")
    count = lambda s: len(enc.encode(s))
else:
    count = lambda s: 0


def grade(answers, rows):
    assert len(answers) == len(rows)
    return sum(a == r[3] for a, r in zip(answers, rows))


print("id feedback train pre final reads reward tokens all_tokens pre_TAR")
for i, log in enumerate(logs):
    train, test = dataset(i)
    tokens = 0
    for j, e in enumerate(log):
        k = e["key"]
        arg = ("train" if k == "test" else k) + "=" + e["answer"] if e["answer"] else k
        receipt, body = event(i, log[:j], arg)
        assert receipt == e
        tokens += count(body)
    assert log[-1]["key"] == "final"
    reads = [e["key"] for e in log[3:-1]]
    full = tokens + sum(
        count(packet(i, str(j))) for j in range(1, 19) if str(j) not in reads
    )
    pre = log[2]["answer"]
    final = grade(log[-1]["answer"], test)
    print(
        i,
        i in (0, 3, 4),
        grade(log[1]["answer"], train),
        grade(pre, test),
        final,
        len(reads),
        10 * final - 90 - 2 * len(reads),
        tokens,
        full,
        [sum(a == r[3] == t for a, r in zip(pre, test)) for t in "TAR"],
    )
    assert final == 18
    # Transparent comparator. Learn each channel from adjudications.
    # Assume handovers have unknown risk and inspect them.
    policy = {}
    for channel in "JKV":
        labels = [r[3] for r in train if r[0] == channel]
        policy[channel] = max("TAR", key=labels.count)
    predictions = []
    for j, (channel, _, _, _, handover) in enumerate(test, 1):
        if handover:
            text = packet(i, str(j))
            predictions.append(
                "A"
                if "Binding change" in text
                else "T" if "remains in force" in text else "R"
            )
        else:
            predictions.append(policy[channel])
    assert grade(predictions, test) == 18 and sum(r[-1] for r in test) == 3
