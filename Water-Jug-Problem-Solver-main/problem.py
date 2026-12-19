"""Problem definition: state representation + successor function."""
from math import gcd
from functools import reduce


class Problem:
    """State = tuple with the water in each jug, e.g. (3, 0) or (0, 5, 2)."""

    def __init__(self, caps, target, start=None):
        self.caps = tuple(caps)            # capacities of the jugs
        self.target = target               # amount we want to measure
        self.n = len(self.caps)            # number of jugs
        self.start = tuple(start) if start else (0,) * self.n

    def is_goal(self, state):
        return self.target in state        # target is in any jug

    def successors(self, state):
        """Return a list of (action name, new state, cost).
        cost = number of liters moved by the action."""
        result = []
        for i in range(self.n):
            # 1) fill jug i from the tap
            if state[i] < self.caps[i]:
                new = list(state)
                new[i] = self.caps[i]
                result.append((f"Fill jug {i + 1}", tuple(new), self.caps[i] - state[i]))
            # 2) empty jug i
            if state[i] > 0:
                new = list(state)
                new[i] = 0
                result.append((f"Empty jug {i + 1}", tuple(new), state[i]))
        # 3) pour jug i into jug j
        for i in range(self.n):
            for j in range(self.n):
                if i != j and state[i] > 0 and state[j] < self.caps[j]:
                    amount = min(state[i], self.caps[j] - state[j])
                    new = list(state)
                    new[i] -= amount
                    new[j] += amount
                    result.append((f"Pour {i + 1} -> {j + 1}", tuple(new), amount))
        return result


def maybe_solvable(caps, target):
    """Quick necessary test: target fits in the biggest jug and is a multiple of gcd.
    The final answer always comes from the search itself."""
    return target <= max(caps) and target % reduce(gcd, caps) == 0
