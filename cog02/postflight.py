"""Check the final merged SDK+harness build and demonstrate the manifest trust boundary."""
from pathlib import Path
import argparse
import json
import subprocess as sp
import sys
from judge import (HERE, OLD, ENV, digest, compare, discover, require, check_cog01, observe)
from transfer import make_board, fixtures
from evidence import validate_inputs, StaleManifest


def main(pilot, final, sdk, harness):
    frozen = json.loads((HERE/"frozen.json").read_bytes())
    require(digest((harness/"src/trial.cpp").read_bytes()) == frozen["judge_cpp_sha256"], "comparator drift")
    for name, sha in frozen["inputs"].items():
        require(digest((HERE/name).read_bytes()) == sha, "changed input: "+name)
    result = json.loads((HERE/"results.json").read_bytes())
    winner = result["retained"]
    source_hash = digest((sdk/"src/work_plan.cpp").read_bytes())
    require(result["candidates"][winner]["decision"] == "complete" and
            source_hash == result["candidates"][winner]["source_sha256"], "source mismatch")
    raw = sp.check_output([sys.executable, "-E", HERE/"oracle.py"], env=ENV, timeout=30)
    require(digest(raw) == frozen["cases_sha256"], "exam drift")
    native = sp.check_output(["ctest", "--test-dir", final.parent, "--output-on-failure"], text=True)
    require("0 tests failed out of 5" in native, "native tests")
    report = dict(native=5, retained=winner, source_sha256=source_hash)
    for group, cases in (("challenge", json.loads((HERE/"challenge.json").read_bytes())),
                         ("unseen", [json.loads(line) for line in raw.splitlines()]),
                         ("transfer", json.loads((HERE/"transfer_cases.json").read_bytes()))):
        checked = compare(pilot, final, cases)
        require(checked["status"] == "pass", group)
        if group != "unseen":
            trial = discover(final, cases)
            require(trial["status"] == "pass" and not trial["selected"], "unnecessary repair")
        report[group] = checked
    report["legacy_digests"] = {s:check_cog01(final,s) for s in ("audit","reuse","benchmark")}
    require(fixtures() == json.loads((HERE/"transfer_cases.json").read_bytes()), "fixture mismatch")

    # Deliberately omit a real edit from the manifest. No planner can recover
    # a missing input from two indistinguishable declarations. Recompute the
    # expected stamp from actual inputs outside the planner before using cache.
    original = fixtures()[1]["board"]["previous"]
    declared = make_board("bad", 165, original)
    real = make_board("bad", 375, original)
    changed = [a["id"] for a,b in zip(real["jobs"],declared["jobs"],strict=True)
               if a["stamp"] != b["stamp"]]
    unsafe = observe(final, declared)
    prior = make_board("initial", 165)
    stale_accepted = True
    try:
        validate_inputs(declared, real, prior)
    except StaleManifest:
        stale_accepted = False
    require(not stale_accepted, "accepted stale manifest")
    validate_inputs(real, make_board("bad", 375), prior)
    corrected = observe(final, real)
    require(changed == ["shipping"] and unsafe["status"] == "complete" and
            corrected["selected"] == ["shipping"], "boundary test")
    report["stale_manifest_control"] = dict(missing_changes=changed, stale_plan=unsafe,
                                           recomputed_plan=corrected, stale_accepted_by_driver=stale_accepted)
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ("pilot","final","sdk","harness"):
        ap.add_argument(k, type=Path)
    a = ap.parse_args()
    main(*(getattr(a,k).resolve() for k in ("pilot","final","sdk","harness")))
