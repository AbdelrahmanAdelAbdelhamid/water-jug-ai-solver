"""Check by program whether a heuristic is admissible and consistent."""
from collections import deque
from problem import Problem
from search import ucs
from heuristics import HEURISTICS


def reachable_states(p):
    seen = {p.start}
    queue = deque([p.start])
    while queue:
        s = queue.popleft()
        for _, s2, _ in p.successors(s):
            if s2 not in seen:
                seen.add(s2)
                queue.append(s2)
    return seen


def check_heuristic(p, hname):
    """admissible: h(s) <= real cost from s to the goal, for every state s.
    consistent : h(s) <= cost(s, s') + h(s') for every move s -> s'."""
    h = HEURISTICS[hname]
    admissible_bad = []
    consistent_bad = []
    states = reachable_states(p)
    for s in states:
        real = ucs(Problem(p.caps, p.target, start=s))     # real cost from s to a goal
        if real.found and h(s, p.target) > real.cost:
            admissible_bad.append((s, h(s, p.target), real.cost))
        for _, s2, c in p.successors(s):
            if h(s, p.target) > c + h(s2, p.target):
                consistent_bad.append((s, s2))
    return {"states": len(states),
            "admissible": len(admissible_bad) == 0,
            "consistent": len(consistent_bad) == 0,
            "admissible_bad": admissible_bad,
            "consistent_bad": consistent_bad}
