"""Tests for the GUI without opening a window.  Run:  python test_gui.py"""
import matplotlib
matplotlib.use("Agg")                  # no real window
import unittest
from gui import JugApp, read_inputs


class TestInputs(unittest.TestCase):
    def test_good_input(self):
        self.assertEqual(read_inputs("4, 3", "2"), ([4, 3], 2))

    def test_bad_inputs(self):
        for caps, target in [("a,b", "2"), ("4", "2"), ("1,2,3,4", "2"), ("4,0", "2"), ("4,3", "-1")]:
            with self.assertRaises(ValueError):
                read_inputs(caps, target)


class TestApp(unittest.TestCase):
    def setUp(self):
        self.app = JugApp()

    def solve(self, caps, target, algo="BFS"):
        self.app.box_caps.set_val(caps)
        self.app.box_target.set_val(target)
        self.app.radio.set_active(["BFS", "DFS", "IDS", "UCS", "A*"].index(algo))
        self.app.on_solve()

    def test_solve_and_step_buttons(self):
        self.solve("4,3", "2")
        self.assertEqual(self.app.result.steps, 4)
        self.app.on_next()
        self.assertEqual(self.app.step, 1)
        self.app.on_prev()
        self.assertEqual(self.app.step, 0)
        for _ in range(10):
            self.app.on_next()
        self.assertEqual(self.app.step, 4)                      # stops at the goal

    def test_every_algorithm(self):
        for algo in ["BFS", "DFS", "IDS", "UCS", "A*"]:
            self.solve("3,5,8", "4", algo)
            self.assertTrue(self.app.result.found, algo)

    def test_play_moves_forward(self):
        self.solve("4,3", "2")
        self.app.on_play()
        self.app.tick()
        self.assertEqual(self.app.step, 1)
        self.app.stop()

    def test_no_solution_and_bad_input(self):
        self.solve("6,4", "3")
        self.assertIsNone(self.app.result)
        self.solve("x", "3")
        self.assertIsNone(self.app.result)

    def test_check_and_tree_buttons(self):
        self.solve("4,3", "2")
        self.app.on_check()
        self.app.on_tree()


if __name__ == "__main__":
    unittest.main(verbosity=2)
