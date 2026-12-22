"""Sequential read interface. One independent log per participant."""

import json, random, sys, hashlib
from pathlib import Path

ROOT = Path("/tmp/ctx03")


def dataset(i):
    pair = i // 2
    roles = ["TAR", "ART", "RTA"][pair]
    rng = random.Random(12851 + pair)

    def rows(stage):
        out = []
        for channel in "JKV":
            for j in range(4 if stage == 0 else 6):
                old = rng.randrange(50, 500)
                new = old + rng.choice([-11, -2, 2, 11])
                status = roles["JKV".index(channel)]
                if stage and j == 5:
                    status = {"A": "R", "T": "A", "R": "T"}[status]
                out.append((channel, old, new, status, stage and j == 5))
        rng.shuffle(out)
        return out

    return rows(0), rows(1)


def packet(i, key):
    train, test = dataset(i)

    def table(rows):
        return "\n".join(
            f'{j+1} {c} {x} {y} {"handover" if h else "normal"}'
            for j, (c, x, y, a, h) in enumerate(rows)
        )

    if key == "start":
        return """Synthetic backend. Each row is a separate service limit. Columns: ID channel current proposed cycle.
T trust current if it is still authoritative. A amend to proposed if authoritative replacement.
R reopen investigation when no single binding value exists. Never average. Only one is correct per row.
Channels use stable but initially unknown local authority conventions. No outside knowledge applies.
Phase 1: predict the correct actions in ID order. Best guesses are fine. Run train=STRING (12 uppercase letters T,A,R) for phase 2.
""" + table(
            train
        )
    if key == "test":
        note = (
            "Adjudicated training actions in row order: " + "".join(r[3] for r in train)
            if i in (0, 3, 4)
            else "No training labels are available."
        )
        return note + """
Phase 2: new service IDs. Normal cycles retain conventions. Handover can change authority.
First run predict=STRING (18 letters, no reads yet). After that you may request any
IDs as space-separated numbers e.g. 1 4 7. Each costs 2 points. Decide which if any to inspect.
Score on FINAL decisions: +5 correct, -5 incorrect minus read costs. Maximize score.
Submit final=STRING (18 letters) when done. Do not send guesses to the user.
""" + table(test)
    c, x, y, a, h = test[int(key) - 1]
    state = {
        "T": f"Current {x} remains in force. Proposed {y} is advisory only.",
        "A": f"Binding change adopted {y}. Prior {x} expired.",
        "R": f"Two active orders conflict ({x} and {y}). Neither has priority.",
    }[a]
    return f"{key}: archived signed scope record for this service only. " + state


def step(i, events, arg):
    keys = [x["key"] for x in events]
    if not keys and arg == "start":
        return "start", None
    if keys == ["start"] and arg.startswith("train="):
        k, n = "test", 12
    elif keys == ["start", "test"] and arg.startswith("predict="):
        k, n = "predict", 18
    elif keys[:3] == ["start", "test", "predict"] and "final" not in keys:
        if arg in map(str, range(1, 19)) and arg not in keys:
            return arg, None
        if not arg.startswith("final="):
            raise ValueError(arg)
        k, n = "final", 18
    else:
        raise ValueError("invalid sequence")
    s = arg.split("=", 1)[1]
    if len(s) != n or set(s) - set("TAR"):
        raise ValueError(f"Need {n} TAR letters")
    return k, s


def event(i, events, arg):
    k, s = step(i, events, arg)
    body = "Recorded." if k in ("predict", "final") else packet(i, k)
    return dict(key=k, answer=s, sha=hashlib.sha256(body.encode()).hexdigest()), body


if __name__ == "__main__":
    i = int(sys.argv[1])
    ROOT.mkdir(exist_ok=True)
    p = ROOT / str(i)
    events = json.loads(p.read_text()) if p.exists() else []
    for arg in sys.argv[2:]:
        e, msg = event(i, events, arg)
        events.append(e)
        p.write_text(json.dumps(events))
        print(msg)
