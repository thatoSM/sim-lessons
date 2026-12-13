"""Lesson 8 exercise solution."""


def reward_fn(old_dist, new_dist, w):
    progress = 10.0 * (old_dist - new_dist)  # positive when we got closer
    time_cost = 0.01                          # every step costs a little, so faster is better
    spin_cost = 0.01 * abs(w)                 # smooth beats twitchy
    return progress - time_cost - spin_cost
