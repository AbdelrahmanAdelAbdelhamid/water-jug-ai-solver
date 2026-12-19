"""Tests for the problem and the algorithms.  Run:  python test_search.py"""
import unittest
from problem import Problem, maybe_solvable
from search import bfs, dfs, ids, ucs, astar, run_all
from heuristic_check import check_heuristic


def path_is_valid(p, result):
    """Every state on the path must be a legal successor of the previous one and the last must be a goal."""
    states = [s for _, s, _ in result.path]
    if states[0] != p.start or not p.is_goal(states[-1]):
        return False
    for a, b in zip(states, states[1:]):
        if b not in [s for _, s, _ in p.successors(a)]:
            return False
    return True


class TestProblem(unittest.TestCase):
    def test_successors_of_start(self):
        p = Problem((4, 3), 2)
        states = [s for _, s, _ in p.successors((0, 0))]
        self.assertEqual(sorted(states), [(0, 3), (4, 0)])      # only the two fills are possible

    def test_pour_amount(self):
        p = Problem((4, 3), 2)
        self.assertIn((1, 3), [s for _, s, _ in p.successors((4, 0))])   # pour 4 -> 3 moves 3 L

    def test_quick_test(self):
        self.assertTrue(maybe_solvable((4, 3), 2))
        self.assertFalse(maybe_solvable((6, 4), 3))             # 3 is not a multiple of gcd = 2
        self.assertFalse(maybe_solvable((4, 3), 9))             # bigger than every jug


class TestAlgorithms(unittest.TestCase):
    def test_all_find_valid_paths(self):
        for caps, t in [((4, 3), 2), ((3, 5, 8), 4)]:
            p = Problem(caps, t)
            for name, r in run_all(p).items():
                self.assertTrue(r.found, name)
                self.assertTrue(path_is_valid(p, r), name)

    def test_bfs_and_ids_have_fewest_steps(self):
        p = Problem((3, 5, 8), 4)
        self.assertEqual(bfs(p).steps, 6)
        self.assertEqual(ids(p).steps, 6)
        self.assertGreaterEqual(dfs(p).steps, 6)

    def test_ucs_and_astar_have_lowest_cost(self):
        p = Problem((3, 5, 8), 4)
        self.assertEqual(ucs(p).cost, 18)
        self.assertEqual(astar(p).cost, 18)
        self.assertGreater(bfs(p).cost, 18)                     # BFS: fewer steps but more water

    def test_no_solution(self):
        self.assertIsNone(run_all(Problem((6, 4), 3)))

    def test_astar_expands_no_more_than_ucs(self):
        p = Problem((3, 5, 8), 4)
        self.assertLessEqual(astar(p).expanded, ucs(p).expanded)


class TestHeuristics(unittest.TestCase):
    def test_h1_is_admissible_and_consistent(self):
        for caps, t in [((4, 3), 2), ((3, 5, 8), 4)]:
            c = check_heuristic(Problem(caps, t), "h1")
            self.assertTrue(c["admissible"])
            self.assertTrue(c["consistent"])

    def test_h2_is_not_admissible(self):
        self.assertFalse(check_heuristic(Problem((3, 5, 8), 4), "h2")["admissible"])

    def test_h2_makes_astar_non_optimal(self):
        p = Problem((3, 4, 7), 6)
        self.assertEqual(astar(p, "h1").cost, 12)
        self.assertEqual(astar(p, "h2").cost, 14)


if __name__ == "__main__":
    unittest.main(verbosity=2)
