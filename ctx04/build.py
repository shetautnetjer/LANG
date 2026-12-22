"""Reconstruct the pre-read boundary. No external calls or model credentials."""
import hashlib
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
source = here.parent / "ctx03"
sys.path.insert(0, str(source))
from trial import dataset, event, packet

logs = json.loads((source / "events.json").read_text())
assert len(logs) == 6
inputs, labels = [], []
for i, log in enumerate(logs):
    for j, rec in enumerate(log):
        key, answer = rec["key"], rec["answer"]
        arg = ("train" if key == "test" else key) + "=" + answer if answer else key
        assert event(i, log[:j], arg)[0] == rec
    assert log[-1]["key"] == "final"
    split = ["train", "validation", "test"][i // 2]
    sid = f"c{i}"
    state = "\n".join([packet(i, "start"), log[1]["answer"], packet(i, "test"),
                       "Provisional actions: " + log[2]["answer"]])
    questions = {}
    reads = [e["key"] for e in log[3:-1]]
    for j, row in enumerate(dataset(i)[1], 1):
        key = str(j)
        questions[key] = dict(type="choice", instructions=f"Inspect record {j} before finalizing?",
                              criteria={"inspect": "Open the record for two points.",
                                        "skip": "Decide using shared evidence or other reads."})
        labels.append(dict(session=sid, split=split, row=j, target=row[3],
                           observed="inspect" if key in reads else "skip",
                           order=reads.index(key)+1 if key in reads else None,
                           final=log[-1]["answer"][j-1],
                           evidence=packet(i, key)))
    inputs.append(dict(session=sid, split=split, state=state, questions=questions))

assert len(labels) == 108
assert sum(r["observed"] == "inspect" for r in labels) == 27
assert len({(r["session"], r["row"]) for r in labels}) == len(labels)
for filename, rows in [("requests", inputs), ("labels", labels)]:
    data = "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows)
    path = here / (filename + ".jsonl")
    if "--write" in sys.argv:
        path.write_text(data)
    assert path.read_text() == data
    print(filename, len(rows), hashlib.sha256(data.encode()).hexdigest())

if "--measure" in sys.argv:
    import tiktoken
    enc = tiktoken.get_encoding("o200k_base")
    for batch in [True, False]:
        total = 0
        for r in inputs:
            groups = [r["questions"]] if batch else [{k:v} for k,v in r["questions"].items()]
            for questions in groups:
                payload = dict(state=r["state"], questions=questions)
                total += len(enc.encode(json.dumps(payload, separators=(",", ":"))))
        print("batched" if batch else "separate", total)
