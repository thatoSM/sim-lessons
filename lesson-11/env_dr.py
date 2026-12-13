"""Lesson 11: the Lesson 8 environment with imperfect physics, and (optionally) a different robot every episode.

Same observations, actions, reward and limits as Lesson 8's GoToGoalEnv, so the Lesson 8 model can be
tested here unchanged. What differs is how the robot MOVES and what it SEES.
"""
import math
import os
import sys
from collections import deque


sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lesson-8'))
from env import (DT, FAR, MAX_STEPS, TOLERANCE, GoToGoalEnv, observe, reward_fn,  # noqa: E402
                 scale_action, wrap_angle)
from physics import NOMINAL, body_speed, lag_alpha, sample_physics, wheel_targets  # noqa: E402


class RealisticGoToEnv(GoToGoalEnv):
    """randomise=True: new random Physics at every reset (domain randomisation).
    physics=...: a fixed robot (use this for evaluation, so every model faces the same robots).
    Neither: the perfect robot of Lesson 8."""

    def __init__(self, randomise=False, strength=1.0, physics=None):
        super().__init__()
        self.randomise = randomise
        self.strength = strength
        self.fixed_physics = physics or NOMINAL

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)  # Lesson 8 picks the goal and heading; we then change the start position
        self.physics = sample_physics(self.np_random, self.strength) if self.randomise else self.fixed_physics
        # Spawn anywhere in the room, not always at the origin. The policy only sees the goal RELATIVE to
        # itself, so shifting both start and goal together keeps the task the same but the numbers different.
        shift = self.np_random.uniform(-3.0, 3.0, size=2)
        self.x, self.y = float(shift[0]), float(shift[1])
        self.goal = (self.goal[0] + self.x, self.goal[1] + self.y)
        self.left = self.right = 0.0  # current wheel speeds
        self.pending = deque([(0.0, 0.0)] * self.physics.latency_steps)  # commands still "on the wire"
        return self._observation(), {}

    def _observation(self):
        p = self.physics
        # WHY noise only here: the robot really is where it is; only its sensor is wrong
        nx = self.x + (self.np_random.normal(0.0, p.pos_noise) if p.pos_noise else 0.0)
        ny = self.y + (self.np_random.normal(0.0, p.pos_noise) if p.pos_noise else 0.0)
        nyaw = self.yaw + (self.np_random.normal(0.0, p.yaw_noise) if p.yaw_noise else 0.0)
        return observe(nx, ny, nyaw, self.goal, self.v, self.w)

    def step(self, action):
        self.steps += 1
        p = self.physics
        # The policy's own last command is what it sees (self.v, self.w), as in Lesson 8
        self.v, self.w = scale_action(action)
        self.pending.append((self.v, self.w))
        v_applied, w_applied = self.pending.popleft()  # a command takes latency_steps to arrive

        target_left, target_right = wheel_targets(v_applied, w_applied, p)
        a = lag_alpha(DT, p.lag_time)
        self.left += a * (target_left - self.left)
        self.right += a * (target_right - self.right)
        v_real, w_real = body_speed(self.left, self.right, p)

        self.x += v_real * math.cos(self.yaw) * DT
        self.y += v_real * math.sin(self.yaw) * DT
        self.yaw = wrap_angle(self.yaw + w_real * DT)

        new_dist = math.hypot(self.goal[0] - self.x, self.goal[1] - self.y)
        reward = reward_fn(self.dist, new_dist, self.w)
        self.dist = new_dist
        reached = new_dist < TOLERANCE
        if reached:
            reward += 5.0
        return self._observation(), reward, reached, self.steps >= MAX_STEPS, {}


def evaluate(model, physics_list, episodes_per_physics=5, seed=0):
    """Run a model on fixed robots. Returns dict: success rate, mean steps to arrive (successes only)."""
    wins, steps_used, total = 0, [], 0
    for k, p in enumerate(physics_list):
        env = RealisticGoToEnv(physics=p)
        for e in range(episodes_per_physics):
            obs, _ = env.reset(seed=seed + 1000 * k + e)
            done = False
            while not done:
                action, _ = model.predict(obs, deterministic=True)
                obs, _, reached, cut, _ = env.step(action)
                done = reached or cut
            total += 1
            if reached:
                wins += 1
                steps_used.append(env.steps)
    return {'success': wins / total, 'seconds': (sum(steps_used) / len(steps_used) * DT) if steps_used else float('nan'),
            'episodes': total}


__all__ = ['RealisticGoToEnv', 'evaluate', 'FAR']
