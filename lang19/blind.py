"""Blind phase. Accept an unlabelled UTF-8 JSON array of questions."""

import json
import sys
from pathlib import Path

from .router import corpus, digest, predict, tokens


def lock(folder, prompts, destination):
    questions = json.loads(prompts.read_text())
    if not isinstance(questions, list) or not all(isinstance(q, str) for q in questions):
        raise ValueError("expected only question strings")
    keys = {frozenset(tokens(q)) for q in questions}
    if not questions or len(keys) != len(questions) or any(tokens(q) in keys for q, _ in corpus()):
        raise ValueError("empty or overlapping set")
    result = dict(freeze=digest(folder / "freeze.json"), questions=digest(prompts),
                  predictions=list(predict(folder, questions)))
    with destination.open("x") as out:
        json.dump(result, out, sort_keys=True)
    print("locked", len(questions), digest(destination))


if __name__ == "__main__":
    lock(*map(Path, sys.argv[1:]))
