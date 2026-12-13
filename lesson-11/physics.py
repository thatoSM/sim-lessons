"""Lesson 11: the "real world" knobs of the pretend robot, and how to randomise them. No ROS here.

Lesson 8 trained on a PERFECT robot: it does exactly what it is told, instantly, and sees its own pose
exactly. A real car has friction, weight, weak or uneven motors, a noisy sensor and delay.
`Physics` holds those imperfections; `sample_physics` draws a random robot.
"""
import math
from collections import deque
from dataclasses import dataclass

WHEEL_SEPARATION = 0.34  # metres, as in the Lesson 4 robot


@dataclass(frozen=True)
class Physics:
    traction: float = 1.0      # 1.0 = no wheel slip. 0.85 = the robot only gets 85% of the wanted forward speed
    turn_scrub: float = 1.0    # 1.0 = turns freely. 0.8 = floor friction fights turning on the spot
    mass_scale: float = 1.0    # 1.0 = nominal. Heavier robots speed up and slow down more slowly
    gain_left: float = 1.0     # motor strength: the left motor really does gain_left * what you ask
    gain_right: float = 1.0
    pos_noise: float = 0.0     # metres: standard deviation of the position the policy SEES
    yaw_noise: float = 0.0     # radians: same for the heading
    latency_steps: int = 0     # how many 0.05 s steps pass before a command takes effect
    wheel_separation: float = WHEEL_SEPARATION  # metres between the wheels: set it to YOUR robot's (Lesson 11 Part 5)

    @property
    def lag_time(self):
        """Seconds the wheels need to follow a new command (first-order lag). 0 = instant, like Lesson 8."""
        return 0.0 if self.mass_scale == 1.0 and self.latency_steps == 0 else 0.08 * self.mass_scale


NOMINAL = Physics()


def sample_physics(rng, strength=1.0):
    """Draw one random robot. `rng` is a numpy Generator. strength 0 = always NOMINAL, 1 = full range.

    Every value is nominal + (random in a range) * strength, so you can turn randomisation up slowly.
    """
    def spread(low, high):
        return float(rng.uniform(low, high)) * strength

    return Physics(
        traction=max(0.2, 1.0 - spread(0.0, 0.4)),            # lose up to 40% of speed to slip (carpet, wet floor)
        turn_scrub=max(0.2, 1.0 - spread(0.0, 0.55)),        # a 2-wheel car with a caster scrubs a lot on carpet
        mass_scale=max(0.3, 1.0 + spread(-0.3, 1.0)),        # from 30% lighter to twice as heavy (battery, payload)
        gain_left=max(0.2, 1.0 + spread(-0.35, 0.35)),       # each motor up to 35% weaker or stronger (cheap motors differ)
        gain_right=max(0.2, 1.0 + spread(-0.35, 0.35)),
        pos_noise=spread(0.0, 0.05),                # up to 5 cm of position noise
        yaw_noise=spread(0.0, 0.1),                 # up to about 6 degrees of heading noise
        latency_steps=int(round(spread(0, 6))),     # up to 6 steps = 0.3 s of delay (USB, Wi-Fi, a slow loop)
    )


def wheel_targets(v, w, physics):
    """Wanted body speed (v, w) -> what each wheel will really try to do, after motor gain."""
    half = physics.wheel_separation / 2.0
    left = (v - w * half) * physics.gain_left
    right = (v + w * half) * physics.gain_right
    return left, right


def body_speed(left, right, physics):
    """Wheel speeds -> actual body speed, after slip and scrub."""
    v = (left + right) / 2.0 * physics.traction
    w = (right - left) / physics.wheel_separation * physics.turn_scrub
    return v, w


def lag_alpha(dt, lag_time):
    """How much of the gap to the target the wheel closes in one step (1.0 = all of it)."""
    return 1.0 if lag_time <= 0.0 else 1.0 - math.exp(-dt / lag_time)


class SimRobot:
    """One imperfect robot you can drive with step(v, w, dt). Same maths as RealisticGoToEnv.step, for rollouts
    that are not Gymnasium episodes (compare_dr.py uses it to follow waypoints)."""

    def __init__(self, physics=NOMINAL, x=0.0, y=0.0, yaw=0.0):
        self.physics = physics
        self.x, self.y, self.yaw = x, y, yaw
        self.left = self.right = 0.0
        self.pending = deque([(0.0, 0.0)] * physics.latency_steps)

    def step(self, v, w, dt):
        p = self.physics
        self.pending.append((v, w))
        v_applied, w_applied = self.pending.popleft()
        target_left, target_right = wheel_targets(v_applied, w_applied, p)
        a = lag_alpha(dt, p.lag_time)
        self.left += a * (target_left - self.left)
        self.right += a * (target_right - self.right)
        v_real, w_real = body_speed(self.left, self.right, p)
        self.x += v_real * math.cos(self.yaw) * dt
        self.y += v_real * math.sin(self.yaw) * dt
        self.yaw = math.atan2(math.sin(self.yaw + w_real * dt), math.cos(self.yaw + w_real * dt))
