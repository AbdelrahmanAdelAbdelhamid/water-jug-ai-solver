"""The search algorithms (all written from scratch): BFS, DFS, IDS, UCS, A*."""
import time
import heapq
from collections import deque
from heuristics import HEURISTICS


class Node:
    def __init__(self, state, parent=None, action="Start", cost=0, depth=0):
        self.state = state
        self.parent = parent
        self.action = action
        self.cost = cost          # g(n): liters moved from the start to this node
        self.depth = depth        # number of steps from the start


def expand(problem, node):
    children = []
    for action, state, c in problem.successors(node.state):
        children.append(Node(state, node, action, node.cost + c, node.depth + 1))
    return children


class Result:
    """Everything we need to know about one run of an algorithm."""

    def __init__(self, name, goal_node, expanded, start_time, note=""):
        self.name = name
        self.found = goal_node is not None
        self.expanded = expanded                       # number of expanded nodes
        self.time = time.perf_counter() - start_time   # seconds
        self.note = note
        self.steps = None
        self.cost = None
        self.path = []                                 # list of (action, state, step cost)
        if goal_node is not None:
            self.steps = goal_node.depth
            self.cost = goal_node.cost
            node = goal_node
            while node is not None:                    # walk back to the root
                step_cost = node.cost - node.parent.cost if node.parent else 0
                self.path.append((node.action, node.state, step_cost))
                node = node.parent
            self.path.reverse()


# ---------------------------------------------------------------- BFS
def bfs(p):
    """Queue (FIFO). Gives the fewest steps."""
    t0 = time.perf_counter()
    queue = deque([Node(p.start)])
    seen = {p.start}
    expanded = 0
    while queue:
        node = queue.popleft()
        expanded += 1
        if p.is_goal(node.state):
            return Result("BFS", node, expanded, t0)
        for child in expand(p, node):
            if child.state not in seen:
                seen.add(child.state)
                queue.append(child)
    return Result("BFS", None, expanded, t0)


# ---------------------------------------------------------------- DFS
def dfs(p):
    """Stack (LIFO). Finds a solution, but not necessarily a short one."""
    t0 = time.perf_counter()
    stack = [Node(p.start)]
    visited = set()
    expanded = 0
    while stack:
        node = stack.pop()
        if node.state in visited:
            continue
        visited.add(node.state)
        expanded += 1
        if p.is_goal(node.state):
            return Result("DFS", node, expanded, t0)
        for child in reversed(expand(p, node)):   # reversed so the first action is tried first
            if child.state not in visited:
                stack.append(child)
    return Result("DFS", None, expanded, t0)


# ---------------------------------------------------------------- IDS
class TooManyNodes(Exception):
    pass


def depth_limited(p, node, limit, counter, max_nodes):
    """Recursive DFS that stops at depth `limit`. Avoids cycles only inside the current path."""
    counter[0] += 1
    if counter[0] > max_nodes:
        raise TooManyNodes()
    if p.is_goal(node.state):
        return node
    if node.depth == limit:
        return None
    on_path = set()
    n = node
    while n is not None:
        on_path.add(n.state)
        n = n.parent
    for child in expand(p, node):
        if child.state not in on_path:
            found = depth_limited(p, child, limit, counter, max_nodes)
            if found is not None:
                return found
    return None


def ids(p, max_nodes=1_000_000):
    """Depth-limited DFS with limit 0, 1, 2, ... Fewest steps, small memory."""
    t0 = time.perf_counter()
    counter = [0]
    try:
        for limit in range(0, 60):
            node = depth_limited(p, Node(p.start), limit, counter, max_nodes)
            if node is not None:
                return Result("IDS", node, counter[0], t0, note=f"limit={limit}")
    except TooManyNodes:
        return Result("IDS", None, counter[0], t0, note="stopped: too many nodes")
    return Result("IDS", None, counter[0], t0)


# ---------------------------------------------------------------- UCS and A*
def best_first(p, name, priority, note=""):
    """Priority queue. UCS and A* differ only in the priority function."""
    t0 = time.perf_counter()
    root = Node(p.start)
    frontier = [(priority(root), 0, root)]       # (priority, tie-breaker, node)
    best_cost = {p.start: 0}
    explored = set()
    expanded = 0
    counter = 0
    while frontier:
        _, _, node = heapq.heappop(frontier)
        if node.state in explored:
            continue
        explored.add(node.state)
        expanded += 1
        if p.is_goal(node.state):                # goal test when the node is POPPED
            return Result(name, node, expanded, t0, note)
        for child in expand(p, node):
            if child.state in explored:
                continue
            if child.cost < best_cost.get(child.state, float("inf")):
                best_cost[child.state] = child.cost
                counter += 1
                heapq.heappush(frontier, (priority(child), counter, child))
    return Result(name, None, expanded, t0, note)


def ucs(p):
    """Expands the cheapest node first: priority = g(n)."""
    return best_first(p, "UCS", lambda n: n.cost)


def astar(p, hname="h1"):
    """Priority = g(n) + h(n)."""
    h = HEURISTICS[hname]
    return best_first(p, "A*", lambda n: n.cost + h(n.state, p.target), note=hname)


ALGORITHMS = {"BFS": bfs, "DFS": dfs, "IDS": ids, "UCS": ucs, "A*": astar}


def run_all(p):
    """Run all five algorithms. Returns None if there is no solution."""
    first = bfs(p)                               # BFS explores everything if no solution exists
    if not first.found:
        return None
    results = {"BFS": first}
    for name, algo in ALGORITHMS.items():
        if name != "BFS":
            results[name] = algo(p)
    return results
