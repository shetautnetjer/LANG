def propose(case):
    """Return the maximal required checks under the prerequisite order."""
    needs = case["needs"]
    memo = {}

    def prerequisites(check):
        if check not in memo:
            ancestors = set(needs[check])
            for parent in needs[check]:
                ancestors.update(prerequisites(parent))
            memo[check] = ancestors
        return memo[check]

    required = set(case["required"])
    implied = set()
    for check in required:
        implied.update(prerequisites(check))

    # Each remaining check can be the last required one to finish, so an
    # exact gate must distinguish the states immediately before and after it.
    return sorted(required - implied)
