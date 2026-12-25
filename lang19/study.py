"""Score locked choices. Numeric vectors are attached only after scoring routes."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .publication import write_json_once

from lang18.audit import pack, ptah

from .compute import compute
from .crystal import CODES, replay, scope
from .router import LABELS, digest
from .vectors import vector


def score(folder, out, picks_sha, key_sha):
    if (digest(folder / "picks.json") != picks_sha
            or digest(folder / "hidden.jsonl") != key_sha):
        raise ValueError("prediction or answer key drift")
    picks = json.loads((folder / "picks.json").read_text(encoding="utf-8"))
    prompts = folder / "prompts.json"
    key = folder / "hidden.jsonl"
    if (picks["questions"] != digest(prompts)
            or picks["freeze"] != digest(folder / "model" / "freeze.json")):
        raise ValueError("picks from different run")
    rows = [json.loads(line) for line in key.read_text(encoding="utf-8").splitlines()]
    if ([r["question"] for r in rows] != json.loads(prompts.read_text(encoding="utf-8"))
            or Counter(r["label"] for r in rows) != {k: 12 for k in LABELS}):
        raise ValueError("incorrect or unaligned evaluation set")
    correct = defaultdict(Counter)
    seen = Counter()
    output = []
    for row, pick in zip(rows, picks["predictions"], strict=True):
        q, gold = row["question"], row["label"]
        choice = pick["boros"]
        for method in ("boros", "cues", "nearest"):
            correct[method][gold] += int(pick[method] == gold)

        # A routing receipt is never a calculation receipt.
        intent = {"question": pack(q), "source": digest(key),
                  "format": "lang19.route.v1", "revision": 1}
        pinned = pack(dict(intent, rule=gold))
        audit = ptah(CODES[choice], CODES[gold], pack(dict(intent, rule=choice)),
                     pinned, host_pin=pinned)
        expected = (set() if choice == gold else
                    {"same", "__equal:decision:matched", "__equal:decision:bound"})
        if ({r["id"] for r in audit["blockers"]} != expected
                or any(r["reason"] != "counterexample" for r in audit["blockers"])
                or bool(audit["receipt"]) != (choice == gold)):
            raise RuntimeError("unexpected decision evidence")
        record = dict(intent, proposed=choice, gold=gold, route_audit=audit)
        if gold != "defer" and choice == gold:
            # Reference built from independently generated counts, never solver output.
            args, unit, value = vector(gold, seen[gold])
            source = "counts.v1/" + gold + "/" + str(seen[gold])
            reference = scope(q, source, 1, dict(rule=gold, version=1, args=args,
                                                unit=unit, value=value))
            pin = pack(reference)
            claim = compute(dict(rule=choice, version=1, args=args, unit=unit))
            crystal = scope(q, source, 1, claim)
            receipt = replay(crystal, reference, pin)
            if not receipt["receipt"]:
                raise RuntimeError("unexpected rejection")
            record.update(crystal=crystal, pin=pin, numeric_audit=receipt)
        seen[gold] += 1
        output.append(record)
    summary = {k: {"correct": sum(v.values()), "by_class": dict(v)}
               for k, v in correct.items()}
    summary.update(routes_issued=sum(bool(r["route_audit"]["receipt"]) for r in output),
                   numeric_issued=sum("numeric_audit" in r for r in output),
                   holdout=digest(key), picks=digest(folder / "picks.json"))
    write_json_once(out, {"summary": summary, "records": output})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    score(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
