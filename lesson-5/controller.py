"""Waypoint following logic. No ROS here either: pose in, speed commands out."""
import math

from pid import PID


def wrap_angle(a):
    """Turn any angle into the range -pi..pi, so 359 degrees becomes -1 degree."""
    return math.atan2(math.sin(a), math.cos(a))


class WaypointController:
    def __init__(self, waypoints, kp=2.0, ki=0.0, kd=0.2,
                 max_speed=0.4, max_turn=1.5, tolerance=0.1):
        self.waypoints = list(waypoints)  # [(x, y), ...]
        self.index = 0
        self.max_speed = max_speed
        self.tolerance = tolerance
        self.heading_pid = PID(kp, ki, kd, out_limit=max_turn)

    @property
    def done(self):
        return self.index >= len(self.waypoints)

    def update(self, x, y, yaw, dt):
        """Return (forward speed, turn rate, reached) for the current pose."""
        if self.done:
            return 0.0, 0.0, False
        gx, gy = self.waypoints[self.index]
        dx, dy = gx - x, gy - y
        distance = math.hypot(dx, dy)
        if distance < self.tolerance:
            self.index += 1
            self.heading_pid.reset()
            return 0.0, 0.0, True
        # Error = how far we must turn to face the waypoint (positive = turn left)
        heading_error = wrap_angle(math.atan2(dy, dx) - yaw)
        turn = self.heading_pid.update(heading_error, dt)
        # Slow down near the waypoint, and when facing the wrong way (cos < 0 would reverse)
        speed = min(self.max_speed, 1.0 * distance) * max(0.0, math.cos(heading_error))
        return speed, turn, False
