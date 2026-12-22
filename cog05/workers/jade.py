def propose(case):
    """Keep only required checks that no other required check implies."""
    needs = case["needs"]
    required = set(case["required"])
    pending = [dep for check in required for dep in needs[check]]
    implied = set()
    while pending:
        check = pending.pop()
        if check not in implied:
            implied.add(check)
            pending.extend(needs[check])

    # Each remaining check can be the last required check to finish.
    return sorted(required - implied)
