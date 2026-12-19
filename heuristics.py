"""Heuristics for A*. state = tuple of amounts, t = target."""


def h1(state, t):
    # distance (in liters) from the target to the closest jug
    return min(abs(x - t) for x in state)


def h2(state, t):
    # same but doubled -> NOT admissible (used only to show why admissibility matters)
    return 2 * min(abs(x - t) for x in state)


HEURISTICS = {"h1": h1, "h2": h2}
