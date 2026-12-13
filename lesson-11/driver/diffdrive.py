"""Lesson 11: the maths of a two-wheeled robot driver, with no ROS and no hardware, so it can be tested.

Three small pieces: turn a velocity command into wheel speeds, turn wheel movement back into odometry,
and a watchdog that stops the robot when commands stop arriving.
"""
import math


def clamp(value, limit):
    return max(-limit, min(limit, value))


def safe_command(v, w, max_linear, max_angular):
    """Limit a velocity command. NaN or infinity (from a crashed node) becomes a stop."""
    if not (math.isfinite(v) and math.isfinite(w)):
        return 0.0, 0.0
    return clamp(v, max_linear), clamp(w, max_angular)


def twist_to_wheels(v, w, separation):
    """Body speed (m/s, rad/s) -> (left, right) wheel speed in m/s."""
    return v - w * separation / 2.0, v + w * separation / 2.0


class DiffDriveOdometry:
    """Dead reckoning from how far each wheel rolled. It drifts (no sensor sees the room), like Lesson 4's /odom."""

    def __init__(self, separation):
        self.separation = separation
        self.x = self.y = self.yaw = 0.0

    def update(self, d_left, d_right):
        """d_left, d_right: metres each wheel rolled since the last call. Returns the distance and turn made."""
        d_centre = (d_left + d_right) / 2.0
        d_yaw = (d_right - d_left) / self.separation
        # WHY the middle heading: the robot turned a little DURING the step, so use the average direction
        mid = self.yaw + d_yaw / 2.0
        self.x += d_centre * math.cos(mid)
        self.y += d_centre * math.sin(mid)
        self.yaw = math.atan2(math.sin(self.yaw + d_yaw), math.cos(self.yaw + d_yaw))
        return d_centre, d_yaw


class CmdWatchdog:
    """Says "stop!" when no velocity command has arrived for `timeout` seconds.

    A real robot keeps rolling at its last speed if the controlling program crashes or Wi-Fi drops.
    This is the cheapest important safety feature of a driver.
    """

    def __init__(self, timeout):
        self.timeout = timeout
        self.last = None  # time of the last command; None = nothing received yet

    def feed(self, now):
        self.last = now

    def expired(self, now):
        return self.last is None or (now - self.last) > self.timeout
