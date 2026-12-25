"""Second pilot only. Freeze text-only predictions before reading annotated args."""

import json
import sys
from pathlib import Path

from .publication import write_json_once

from .router import corpus, digest, features, index, tokens


def guarded(question, pick, lookup):
    _, counts, nearest = features(question, lookup)
    scores = pick["scores"]
    if (not tokens(question) or not max(counts + nearest)
            or scores.count(max(scores)) != 1 or pick["boros"] == "defer"):
        return "defer"
    if pick["nearest"] == "posterior" and nearest.count(max(nearest)) == 1:
        return "posterior"
    return pick["cues"] if counts.count(max(counts)) == 1 else "defer"


def lock(folder, first):
    prompts = json.loads((folder / "prompts.json").read_text(encoding="utf-8"))
    seen = {frozenset(tokens(q)) for q in json.loads(first.read_text(encoding="utf-8"))}
    if any(tokens(q) in seen for q in prompts):
        raise ValueError("overlap with pilot")
    path = folder / "picks.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["questions"] != digest(folder / "prompts.json"):
        raise ValueError("stale prompts")
    lookup = index(corpus())
    for q, pick in zip(prompts, data["predictions"], strict=True):
        pick["hybrid"] = guarded(q, pick, lookup)
    write_json_once(folder / "locked.json", data)
    print(digest(folder / "locked.json"))


if __name__ == "__main__":
    lock(*map(Path, sys.argv[1:]))
