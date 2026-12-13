"""Offline tests: no ROS, no Gazebo. Run from the lesson-5 folder: python3 -m unittest discover tests"""
import importlib.util
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LESSON = os.path.dirname(HERE)
sys.path.insert(0, LESSON)

from controller import WaypointController
from pid import PID
from sim_test import simulate


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PidTests(unittest.TestCase):
    def test_p_only(self):
        self.assertAlmostEqual(PID(2.0).update(0.5, 0.1), 1.0)

    def test_integral_grows(self):
        pid = PID(0.0, ki=1.0)
        pid.update(1.0, 0.1)
        self.assertAlmostEqual(pid.update(1.0, 0.1), 0.2)

    def test_derivative_reacts_to_change(self):
        pid = PID(0.0, kd=1.0)
        pid.update(0.0, 0.1)
        self.assertAlmostEqual(pid.update(0.1, 0.1), 1.0)

    def test_output_limit(self):
        self.assertEqual(PID(10.0, out_limit=1.5).update(5.0, 0.1), 1.5)

    def test_anti_windup(self):
        pid = PID(0.0, ki=1.0, out_limit=1.0)
        for _ in range(1000):
            pid.update(10.0, 0.1)
        self.assertLessEqual(abs(pid.integral), 1.0)


class WaypointTests(unittest.TestCase):
    def test_visits_square_and_finishes(self):
        square = [(2.0, 0.0), (2.0, 2.0), (0.0, 2.0), (0.0, 0.0)]
        ctl = WaypointController(square)
        x, y, _ = simulate(ctl, seconds=60.0, verbose=False)
        self.assertTrue(ctl.done)
        self.assertLess(math.hypot(x, y), 0.15)

    def test_wrap_angle(self):
        from controller import wrap_angle
        self.assertAlmostEqual(wrap_angle(2 * math.pi + 0.1), 0.1)


class ExerciseSolutionTests(unittest.TestCase):
    """The solution folder must really work, or the exercise would teach nothing."""

    def test_line_follower_solution_converges_to_line(self):
        from check_exercise import run
        y, yaw, highest = run(os.path.join(LESSON, 'solution_try_first_before_opening', 'line_follower.py'))
        self.assertLess(abs(y - 1.0), 0.05)
        self.assertLess(abs(yaw), 0.1)
        self.assertLess(highest, 1.15)  # little overshoot

    def test_exercise_starter_loads_and_does_nothing_yet(self):
        mod = load(os.path.join(LESSON, 'exercise', 'line_follower.py'), 'ex')
        ctl = mod.LineController(line_y=1.0, speed=0.3)
        _, w = ctl.update(0.0, 0.0, 0.0, 0.05)
        self.assertEqual(w, 0.0)  # TODOs not done: no turning


if __name__ == '__main__':
    unittest.main()
