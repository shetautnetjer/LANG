"""Replay a simulated release-check handoff using the offline adi-harness planner."""
import argparse
import json
import subprocess


def receipt(job, revision="b2", kind="observed"):
    run = "forecast-07" if kind == "predicted" else "run-12"
    return dict(revision=revision, kind=kind, verdict="pass",
                evidence=f"fixture/release-check/{revision}/{run}/{job}")


def plan(binary, board):
    request = dict(kind="EXPLICIT_TASK", raw_text="Schedule release checks",
                   attachments={"work_board": board})
    proc = subprocess.run([binary, "turn", "--no-identity", "--max-llm-calls", "0"],
                          input=json.dumps(request), capture_output=True,
                          check=True, text=True, timeout=15)
    decision = json.loads(proc.stdout)["result"]["work_plan"]
    return {key: decision[key] for key in ("status", "selected")}


def replay(binary):
    jobs = [
        dict(id="lint", cost=1, needs=[], receipt=receipt("lint")),
        dict(id="render", cost=3, needs=["lint"], score=.9,
             receipt=receipt("render", "b1")),
        dict(id="audio", cost=1, needs=[], score=.6,
             receipt=receipt("audio", kind="predicted")),
        dict(id="credits", cost=1, needs=[], score=.2),
        dict(id="verify", cost=1, needs=["render", "audio", "credits"]),
    ]
    board = dict(goal="release-check", revision="b2", budget=4, workers=2, jobs=jobs)
    first = plan(binary, board)
    if first["status"] != "dispatch":
        raise RuntimeError(f"Expected a dispatch, received {first}")
    index = {job["id"]: job for job in jobs}
    spent = 0
    for name in first["selected"]:
        spent += index[name]["cost"]
        index[name]["receipt"] = receipt(name)
    board["budget"] -= spent
    second = plan(binary, board)
    pending = [j["id"] for j in jobs if "receipt" not in j or
               j["receipt"]["kind"] != "observed" or
               j["receipt"]["revision"] != board["revision"] or
               j["receipt"]["verdict"] != "pass"]
    return dict(goal=board["goal"], revision=board["revision"], first=first,
                simulated_passes=first["selected"], spent=spent,
                remaining_budget=board["budget"], next=second, pending=pending,
                achieved=second["status"] == "complete")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("binary", help="path to adi-harness")
    print(json.dumps(replay(cli.parse_args().binary), separators=(",", ":")))
