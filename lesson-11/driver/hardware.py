"""Lesson 11: the hardware layer. The driver node talks to this interface and never to pins or motors.

    MockHardware  a simulated robot (uses Lesson 11's Physics): for CI, the simulator, and learning
    GpioHardware  real DC motors on a Raspberry Pi through an L298N driver, with slot-sensor encoders

Both have the same four methods, so the ROS node, its watchdog and the odometry are tested without a robot.
"""
import math
import os
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from physics import NOMINAL, lag_alpha  # noqa: E402


class Hardware:
    def set_wheel_speeds(self, left, right):
        """Wanted wheel speeds in m/s (negative = backwards)."""
        raise NotImplementedError

    def read_ticks(self):
        """Total encoder ticks so far, as (left, right). Always counts UP in the forward direction."""
        raise NotImplementedError

    def stop(self):
        self.set_wheel_speeds(0.0, 0.0)

    def close(self):
        self.stop()


class MockHardware(Hardware):
    """Pretend motors and encoders. Imperfect on purpose when given a Physics: motor gains, lag, latency."""

    def __init__(self, wheel_radius, ticks_per_rev, physics=NOMINAL, clock=None, step=0.02):
        self.circumference = 2.0 * math.pi * wheel_radius
        self.ticks_per_rev = ticks_per_rev
        self.physics = physics
        self.step = step  # simulation step in seconds
        self.clock = clock
        self.t_last = None
        self.target = (0.0, 0.0)
        self.speed = [0.0, 0.0]   # actual wheel speeds, m/s
        self.dist = [0.0, 0.0]    # metres rolled, forward positive
        # latency: commands wait `latency_steps` simulation steps before they reach the "motors"
        self.pipe = deque([(0.0, 0.0)] * physics.latency_steps)

    def set_wheel_speeds(self, left, right):
        self.target = (left, right)

    def _advance(self, dt):
        p = self.physics
        a = lag_alpha(self.step, p.lag_time)
        self.pipe.append(self.target)
        left, right = self.pipe.popleft()
        goal = (left * p.gain_left, right * p.gain_right)
        for i in (0, 1):
            self.speed[i] += a * (goal[i] - self.speed[i])
            self.dist[i] += self.speed[i] * dt

    def read_ticks(self):
        now = self.clock() if self.clock else None
        if now is not None:
            if self.t_last is not None:
                elapsed = now - self.t_last
                # fixed small steps, so the lag and latency behave the same however often we are asked
                while elapsed > 1e-9:
                    dt = min(self.step, elapsed)
                    self._advance(dt)
                    elapsed -= dt
            self.t_last = now
        # int(): a real encoder only counts whole ticks, which is exactly the quantisation error to expect
        per_metre = self.ticks_per_rev / self.circumference
        return int(self.dist[0] * per_metre), int(self.dist[1] * per_metre)


class GpioHardware(Hardware):
    """Raspberry Pi + L298N (or any driver with two direction pins and one PWM pin per motor).

    Encoders are slot sensors (LM393 modules): ONE pulse per slot and no direction, so the direction is taken
    from the sign of the last command. Fine for a slow lesson robot; real quadrature encoders are better.
    NOT tested on real hardware (see AUDIT.md). The pin numbers are BCM numbers, set in params_pi.yaml.
    """

    def __init__(self, pins, max_wheel_speed, wheel_radius, ticks_per_rev, min_duty=0.35):
        from gpiozero import DigitalInputDevice, Motor  # imported here: not installed on the PC
        self.max_wheel_speed = max_wheel_speed
        # Gear motors do not move below some duty cycle (static friction): below it we use 0, above it we
        # remap, so a small command is not lost.
        self.min_duty = min_duty
        self.circumference = 2.0 * math.pi * wheel_radius
        self.ticks_per_rev = ticks_per_rev
        self.motors = [Motor(forward=pins['left_in1'], backward=pins['left_in2'], enable=pins['left_en'], pwm=True),
                       Motor(forward=pins['right_in1'], backward=pins['right_in2'], enable=pins['right_en'], pwm=True)]
        self.ticks = [0, 0]
        self.direction = [1, 1]
        self.sensors = [DigitalInputDevice(pins['left_encoder'], pull_up=True),
                        DigitalInputDevice(pins['right_encoder'], pull_up=True)]
        self.sensors[0].when_activated = lambda: self._tick(0)
        self.sensors[1].when_activated = lambda: self._tick(1)

    def _tick(self, side):
        self.ticks[side] += self.direction[side]

    def _duty(self, speed):
        """m/s -> motor value in -1..1 (sign = direction)."""
        if speed == 0.0:
            return 0.0
        fraction = min(abs(speed) / self.max_wheel_speed, 1.0)
        return math.copysign(self.min_duty + (1.0 - self.min_duty) * fraction, speed)

    def set_wheel_speeds(self, left, right):
        for side, speed in enumerate((left, right)):
            if speed != 0.0:
                self.direction[side] = 1 if speed > 0 else -1
            self.motors[side].value = self._duty(speed)

    def read_ticks(self):
        return self.ticks[0], self.ticks[1]

    def close(self):
        self.stop()
        for device in (*self.motors, *self.sensors):
            device.close()
