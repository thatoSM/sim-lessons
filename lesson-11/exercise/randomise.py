"""Lesson 11 exercise: write the randomiser. Each episode the robot gets different "real world" numbers.

Check with:  python3 check_exercise.py
"""
from physics import NOMINAL, Physics  # noqa: F401  (NOMINAL is the perfect robot, handy for TODO 1)


def sample_physics(rng, strength=1.0):
    """rng: a numpy Generator (use rng.uniform(low, high)). strength: 0 = perfect robot, 1 = realistic, 2 = harsh."""

    def spread(low, high):
        return float(rng.uniform(low, high)) * strength  # strength 0 shrinks every random offset to 0

    # TODO 1: the motors. Draw gain_left and gain_right as 1.0 + spread(-0.35, 0.35) each. Use max(0.2, ...)
    #         so a motor never gets a gain near 0 or below.
    # TODO 2: the delay. latency_steps = int(round(spread(0, 6))). Each step is 0.05 s.
    # TODO 3: the sensor. pos_noise = spread(0.0, 0.05) metres and yaw_noise = spread(0.0, 0.1) radians.
    return Physics(
        traction=max(0.2, 1.0 - spread(0.0, 0.4)),
        turn_scrub=max(0.2, 1.0 - spread(0.0, 0.55)),
        mass_scale=max(0.3, 1.0 + spread(-0.3, 1.0)),
    )
