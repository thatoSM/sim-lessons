"""The program that gets evolved: a waypoint follower (the Lesson 5 PID, in one file).

Only the part between EVOLVE-BLOCK-START and EVOLVE-BLOCK-END may change. The score and the safety
limits live in other files that the language model never sees or edits.
"""
import math

MAX_SPEED = 0.4  # m/s    the scorer clamps to these, so evolved code cannot ask for more
MAX_TURN = 1.5   # rad/s


# EVOLVE-BLOCK-START
class Controller:
    """Pose in, speed commands out. Same job as Lesson 5's WaypointController."""

    def __init__(self, waypoints):
        self.waypoints = list(waypoints)
        self.index = 0
        self.kp = 2.0
        self.kd = 0.2
        self.tolerance = 0.1
        self.prev_error = None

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
            self.prev_error = None
            return 0.0, 0.0, True
        error = math.atan2(math.sin(math.atan2(dy, dx) - yaw), math.cos(math.atan2(dy, dx) - yaw))
        derivative = 0.0 if self.prev_error is None else (error - self.prev_error) / dt
        self.prev_error = error
        turn = self.kp * error + self.kd * derivative
        speed = min(MAX_SPEED, 1.0 * distance) * max(0.0, math.cos(error))
        return speed, turn, False
# EVOLVE-BLOCK-END
