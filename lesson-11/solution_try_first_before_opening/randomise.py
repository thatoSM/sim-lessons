"""Lesson 11 exercise solution."""
from physics import Physics


def sample_physics(rng, strength=1.0):
    def spread(low, high):
        return float(rng.uniform(low, high)) * strength

    return Physics(
        traction=max(0.2, 1.0 - spread(0.0, 0.4)),
        turn_scrub=max(0.2, 1.0 - spread(0.0, 0.55)),
        mass_scale=max(0.3, 1.0 + spread(-0.3, 1.0)),
        gain_left=max(0.2, 1.0 + spread(-0.35, 0.35)),
        gain_right=max(0.2, 1.0 + spread(-0.35, 0.35)),
        pos_noise=spread(0.0, 0.05),
        yaw_noise=spread(0.0, 0.1),
        latency_steps=int(round(spread(0, 6))),
    )
