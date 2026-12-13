"""Lesson 8: the robot as a Gymnasium environment (no ROS, no Gazebo), so training is fast.

Gymnasium is the standard "game" interface for RL: reset() starts an episode, step(action) plays one
tick and returns (observation, reward, terminated, truncated, info).

The physics is the same pretend robot as Lesson 5's sim_test.py: it moves forward v and turns w.
"""
import math

import gymnasium as gym
import numpy as np
from gymnasium import spaces

DT = 0.05            # one step = 0.05 s = the 20 Hz control loop of the Lesson 5 follower
MAX_SPEED = 0.4      # same limits as the PID follower, so the comparison is fair
MAX_TURN = 1.5
TOLERANCE = 0.1      # "reached" = closer than this many metres
MAX_STEPS = 400      # 20 s per goal, then the episode is cut off
FAR = 4.0            # goals are sampled up to this far away


def wrap_angle(a):
    return math.atan2(math.sin(a), math.cos(a))


def observe(x, y, yaw, goal, v, w):
    """What the policy sees. Relative to the robot, so it works for any waypoint anywhere.

    Returns [distance / FAR, cos(error), sin(error), v / MAX_SPEED, w / MAX_TURN].
    WHY cos and sin and not the angle itself: the angle jumps from +pi to -pi, cos/sin do not.
    """
    dx, dy = goal[0] - x, goal[1] - y
    err = wrap_angle(math.atan2(dy, dx) - yaw)
    return np.array([math.hypot(dx, dy) / FAR, math.cos(err), math.sin(err),
                     v / MAX_SPEED, w / MAX_TURN], dtype=np.float32)


class GoToGoalEnv(gym.Env):
    """Drive from a random start pose to one random goal point."""

    def __init__(self):
        # Actions are in -1..1 (what neural networks like) and scaled to real speeds below
        self.action_space = spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float32)
        self.observation_space = spaces.Box(-np.inf, np.inf, shape=(5,), dtype=np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)  # seeds self.np_random
        self.x = self.y = 0.0
        self.yaw = float(self.np_random.uniform(-math.pi, math.pi))
        angle = float(self.np_random.uniform(-math.pi, math.pi))
        dist = float(self.np_random.uniform(0.5, FAR))
        self.goal = (dist * math.cos(angle), dist * math.sin(angle))
        self.v = self.w = 0.0
        self.steps = 0
        self.dist = dist
        return observe(self.x, self.y, self.yaw, self.goal, self.v, self.w), {}

    def step(self, action):
        self.steps += 1
        self.v, self.w = scale_action(action)
        self.x += self.v * math.cos(self.yaw) * DT
        self.y += self.v * math.sin(self.yaw) * DT
        self.yaw = wrap_angle(self.yaw + self.w * DT)

        new_dist = math.hypot(self.goal[0] - self.x, self.goal[1] - self.y)
        reward = reward_fn(self.dist, new_dist, self.w)
        self.dist = new_dist
        reached = new_dist < TOLERANCE
        if reached:
            reward += 5.0  # a clear "well done" at the end
        obs = observe(self.x, self.y, self.yaw, self.goal, self.v, self.w)
        return obs, reward, reached, self.steps >= MAX_STEPS, {}


def scale_action(action):
    """-1..1 -> real speeds. Forward only (0..MAX_SPEED), like the PID follower, which never reverses."""
    v = (float(np.clip(action[0], -1.0, 1.0)) + 1.0) / 2.0 * MAX_SPEED
    w = float(np.clip(action[1], -1.0, 1.0)) * MAX_TURN
    return v, w


def reward_fn(old_dist, new_dist, w):
    """The most important function in RL: it is the ONLY thing that tells the robot what you want.

    +  getting closer to the goal (metres gained this step, scaled up)
    -  a small cost every step, so slow is worse than fast
    -  a small cost for spinning, so it prefers smooth paths over wobbling
    """
    return 10.0 * (old_dist - new_dist) - 0.01 - 0.01 * abs(w)
