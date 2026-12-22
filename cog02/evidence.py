"""Validate local definitions against a fresh manifest before offering to reuse evidence.

The caller must reconstruct manifests from authoritative inputs independently of
the board. This checks definitions and edges only. It cannot certify raw receipts.
"""


class StaleManifest(ValueError):
    pass


def definitions(board):
    rows = {}
    for job in board["jobs"]:
        if job["id"] in rows or not job["stamp"] or len(set(job["needs"])) != len(job["needs"]):
            raise StaleManifest("ambiguous job definitions")
        rows[job["id"]] = (job["stamp"], tuple(sorted(job["needs"])))
    if not rows:
        raise StaleManifest("empty manifest")
    return board["goal"], board["revision"], rows


def validate_inputs(board, fresh, prior=None):
    try:
        if definitions(board) != definitions(fresh):
            raise StaleManifest("current inputs disagree")
        if ("previous" in board) != (prior is not None):
            raise StaleManifest("history scope disagrees")
        if prior is not None and ("previous" in board["previous"] or
                                  definitions(board["previous"]) != definitions(prior)):
            raise StaleManifest("previous inputs disagree")
    except (KeyError, TypeError) as error:
        raise StaleManifest("incomplete manifest") from error
