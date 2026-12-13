"""Offline tests: no ROS, no Gazebo. Run from the lesson-8 folder: python3 -m unittest discover tests"""
import os
import sys
import unittest

import numpy as np

LESSON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, LESSON)

import env  # noqa: E402
from gymnasium.utils.env_checker import check_env  # noqa: E402
from policy import RLController, WaypointController  # noqa: E402


class FakeModel:
    """Stands in for a trained model: always drives straight ahead at full speed."""
    def predict(self, obs, deterministic=True):
        return np.array([1.0, 0.0], dtype=np.float32), None


class TestEnv(unittest.TestCase):
    def test_gymnasium_api(self):
        check_env(env.GoToGoalEnv())  # raises if the env breaks Gymnasium's rules

    def test_reset_is_reproducible(self):
        e = env.GoToGoalEnv()
        a, _ = e.reset(seed=3)
        b, _ = e.reset(seed=3)
        np.testing.assert_array_equal(a, b)

    def test_driving_straight_at_goal_reaches_it(self):
        e = env.GoToGoalEnv()
        e.reset(seed=0)
        e.yaw = np.arctan2(e.goal[1], e.goal[0])  # face the goal
        for _ in range(env.MAX_STEPS):
            _, _, reached, cut, _ = e.step(np.array([1.0, 0.0]))
            if reached or cut:
                break
        self.assertTrue(reached)

    def test_scale_action_limits(self):
        self.assertEqual(env.scale_action([-1.0, 0.0]), (0.0, 0.0))
        v, w = env.scale_action([5.0, -5.0])  # out-of-range values are clipped
        self.assertAlmostEqual(v, env.MAX_SPEED)
        self.assertAlmostEqual(w, -env.MAX_TURN)

    def test_reward_prefers_progress(self):
        self.assertGreater(env.reward_fn(1.0, 0.9, 0.0), env.reward_fn(1.0, 1.1, 0.0))


class TestController(unittest.TestCase):
    def test_same_interface_as_pid(self):
        pid = WaypointController([(1.0, 0.0)])
        rl = RLController(FakeModel(), [(1.0, 0.0)])
        for c in (pid, rl):
            v, w, reached = c.update(0.0, 0.0, 0.0, 0.05)
            self.assertFalse(reached)
            self.assertGreater(v, 0.0)

    def test_moves_to_next_waypoint_when_close(self):
        rl = RLController(FakeModel(), [(1.0, 0.0), (2.0, 0.0)])
        _, _, reached = rl.update(0.95, 0.0, 0.0, 0.05)
        self.assertTrue(reached)
        self.assertEqual(rl.index, 1)


if __name__ == '__main__':
    unittest.main()
