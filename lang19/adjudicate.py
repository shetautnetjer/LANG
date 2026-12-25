"""Evaluate fresh, annotated numeric tasks, with the original ranker unchanged."""

import json
import sys
from collections import Counter
from pathlib import Path

from .publication import write_json_once

from lang18.audit import pack, ptah

from .compute import compute
from .crystal import CODES, replay, scope
from .router import digest


def run(folder, out, predictions_sha, key_sha, freeze_sha):
    key = folder / "hidden.jsonl"
    predictions = folder / "locked.json"
    if digest(key) != key_sha or digest(predictions) != predictions_sha:
        raise ValueError("unrecognized key or prediction file")
    data = json.loads(predictions.read_text(encoding="utf-8"))
    prompts = folder / "prompts.json"
    rows = [json.loads(s) for s in key.read_text(encoding="utf-8").splitlines()]
    if (data["questions"] != digest(prompts) or data["freeze"] != freeze_sha
            or [r["question"] for r in rows] != json.loads(prompts.read_text(encoding="utf-8"))
            or Counter(r["label"] for r in rows) != {k: 5 for k in CODES}):
        raise ValueError("unaligned key, prompts or model")
    methods = ("boros", "cues", "nearest", "hybrid")
    counts = {name: Counter() for name in methods}
    results = []
    for row, pick in zip(rows, data["predictions"], strict=True):
        gold, q = row["label"], row["question"]
        intent = scope(q, key_sha, 1, {"rule": gold})
        pin = pack(intent)
        if gold != "defer":
            call = dict(rule=gold, version=1, args=row["args"], unit=row["unit"])
            reference = scope(q, key_sha, 1, dict(call, value=row["value"]))
            ref_pin = pack(reference)
            calculated = compute(call)
            if calculated != reference["claim"]:
                raise ValueError("answer key disagreement for " + pack(q))
        for method in methods:
            proposed = pick[method]
            route = scope(q, key_sha, 1, {"rule": proposed})
            audit = ptah(CODES[proposed], CODES[gold], pack(route), pin, host_pin=pin)
            expected = [] if proposed == gold else [
                "same", "__equal:decision:matched", "__equal:decision:bound"
            ]
            if (sorted(b["id"] for b in audit["blockers"]) != sorted(expected)
                    or any(b["reason"] != "counterexample" for b in audit["blockers"])
                    or bool(audit["receipt"]) != (proposed == gold)):
                raise RuntimeError("unexpected routing verdict")
            result = dict(method=method, intent=intent, selected=proposed, audit=audit)
            if proposed != gold:
                counts[method]["withheld"] += 1
            elif proposed == "defer":
                counts[method]["correct_defer"] += 1
            else:
                crystal = scope(q, key_sha, 1, calculated)
                evidence = replay(crystal, reference, ref_pin)
                if not evidence["receipt"]:
                    raise RuntimeError("calculation withheld")
                result.update(crystal=crystal, receipt=evidence, reference_pin=ref_pin)
                counts[method]["numeric"] += 1
            results.append(result)
    write_json_once(out, dict(answers=key_sha, predictions=predictions_sha,
                              summary=counts, records=results))
    print(json.dumps(counts))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
