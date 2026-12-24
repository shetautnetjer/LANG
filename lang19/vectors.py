"""Small synthetic fixtures derived from integer observations, independent of the dispatcher."""

from fractions import Fraction


def vector(label: str, i: int) -> tuple[dict, str, str]:
    """Build one of twelve cases per label. References use counts or integer ticks.

    Fractions encode the inputs and final answer. No solver, model, or registry
    output is used to derive labels or reference values.
    """
    if type(i) is not int or not 0 <= i < 12:
        raise ValueError("case index must be an integer in 0..11")

    def ratio(a, b=1):
        return str(Fraction(a, b))

    n = 2 + i % 4
    order = list(range(n))
    if i % 2:
        order.reverse()
    order = order[i // 4:] + order[:i // 4]
    scale = 2 + i % 3

    if label in ("weighted", "expectation"):
        # Expand frequencies into the original observations. Both answers
        # are plain sample averages, even with zero-frequency categories.
        ticks = [i - 5 + (3 * j if j % 2 else -2 * j) for j in order]
        offset = i if label == "weighted" else 2 * i + 1
        counts = [(j + offset) % 4 for j in order]
        sample = [t for t, c in zip(ticks, counts) for _ in range(c)]
        expected = ratio(sum(sample), scale * len(sample))
        values = [ratio(t, scale) for t in ticks]
        if label == "weighted":
            weights = [ratio(c, scale) for c in counts]
            return {"values": values, "weights": weights}, "score", expected
        probabilities = [ratio(c, len(sample)) for c in counts]
        return {"values": values, "probabilities": probabilities}, "utility", expected

    if label == "posterior":
        # Count true positives among all positives in a two-class population.
        cases, controls = 5 + i, 17 - i
        tp = (3 * i) % (cases + 1)
        fp = (i + 1) % 5
        args = {
            "prior": ratio(cases, cases + controls),
            "sensitivity": ratio(tp, cases),
            "false_positive": ratio(fp, controls),
        }
        return args, "probability", ratio(tp, tp + fp)

    if label == "evc":
        # Start from a known net gain and reconstruct the gross outcome.
        current, cost, gain = 8 + i, i % 5, i - 5
        args = {
            "improved": ratio(current + cost + gain, 24),
            "current": ratio(current, 24),
            "cost": ratio(cost, 24),
        }
        return args, "utility", ratio(gain, 24)

    if label == "feasible":
        # Reserve the best affordable reward, then construct distractors.
        # The winner need not be the most expensive affordable item.
        last = (i // 4 + i) % n
        costs = [i + 2 * j + 1 for j in range(n)]
        winner = i % (last + 1)
        best = 2 * i - 4
        rewards = [best - j - 1 if j <= last else best + j for j in range(n)]
        rewards[winner] = best
        args = {
            "costs": [ratio(costs[j], scale) for j in order],
            "utilities": [ratio(rewards[j], scale) for j in order],
            "budget": ratio(costs[last] + i % 2, scale),
        }
        return args, "utility", ratio(best, scale)

    raise ValueError(f"unknown label: {label}")
