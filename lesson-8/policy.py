"""Lesson 8: turn a trained model into the same interface as Lesson 5's WaypointController.

Both controllers have update(x, y, yaw, dt) -> (speed, turn, reached), so the comparison and the ROS node
do not care which one they hold.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# WHY: the PID controller is the one from Lesson 5; we reuse it instead of copying it
sys.path.insert(0, os.path.join(HERE, '..', 'lesson-5'))

from controller import WaypointController  # noqa: E402,F401  (re-exported for compare.py)
from env import TOLERANCE, GoToGoalEnv, observe, scale_action  # noqa: E402


class RLController:
    def __init__(self, model, waypoints, tolerance=TOLERANCE):
        self.model = model
        self.waypoints = list(waypoints)
        self.index = 0
        self.tolerance = tolerance
        self.v = self.w = 0.0  # the policy also sees its own last command, as it did in training

    @property
    def done(self):
        return self.index >= len(self.waypoints)

    def update(self, x, y, yaw, dt):
        if self.done:
            return 0.0, 0.0, False
        goal = self.waypoints[self.index]
        if ((goal[0] - x) ** 2 + (goal[1] - y) ** 2) ** 0.5 < self.tolerance:
            self.index += 1
            return 0.0, 0.0, True
        obs = observe(x, y, yaw, goal, self.v, self.w)
        # deterministic=True: no random exploration noise when we are not training
        action, _ = self.model.predict(obs, deterministic=True)
        self.v, self.w = scale_action(action)
        return self.v, self.w, False


def load_model(path):
    from stable_baselines3 import PPO  # imported here so env.py users do not need it
    # WHY custom_objects: a saved model also contains pickled numpy arrays and functions, which fail to
    # load when numpy or Python differs between the PC that trained it and the one that loads it
    # (Ubuntu 24.04 has numpy 1.x). Replacing them is the documented fix; only the network weights matter.
    spaces = GoToGoalEnv()
    return PPO.load(path, device='cpu', custom_objects={
        'observation_space': spaces.observation_space, 'action_space': spaces.action_space,
        'lr_schedule': lambda _: 0.0, 'clip_range': lambda _: 0.0,
        '_last_obs': None, '_last_episode_starts': None})
