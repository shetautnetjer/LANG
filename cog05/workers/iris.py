def propose(case):
    """Keep only required checks that no other required check implies."""
    needs = case["needs"]
    required = set(case["required"])
    implied = set()
    pending = [dep for check in required for dep in needs[check]]
    while pending:
        check = pending.pop()
        if check not in implied:
            implied.add(check)
            pending.extend(needs[check])

    # A gate and its prerequisite closure hold in exactly the same states.
    # Each maximal member of that closure must be named to generate it.
    return sorted(required - implied)
