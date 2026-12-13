"""A PID controller. No ROS in this file, so you can test it anywhere (python3 -m unittest)."""


class PID:
    """Turns an error (how far from the goal) into a correction.

    P (proportional): push in proportion to the error now.
    I (integral):     push harder the longer the error stays. Cures a steady leftover error.
    D (derivative):   push against fast change. Calms overshoot and wobble.
    """

    def __init__(self, kp, ki=0.0, kd=0.0, out_limit=None):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.out_limit = out_limit  # the biggest correction allowed (+ or -), or None
        self.integral = 0.0
        self.prev_error = None

    def reset(self):
        self.integral = 0.0
        self.prev_error = None

    def update(self, error, dt):
        if dt <= 0.0:
            return 0.0
        self.integral += error * dt
        if self.out_limit is not None and self.ki != 0.0:
            # WHY clamp: if the robot is stuck, the integral would grow forever ("windup")
            # and cause a huge overshoot later
            limit = self.out_limit / abs(self.ki)
            self.integral = max(-limit, min(limit, self.integral))
        # First call has no previous error, so there is no derivative yet
        derivative = 0.0 if self.prev_error is None else (error - self.prev_error) / dt
        self.prev_error = error
        out = self.kp * error + self.ki * self.integral + self.kd * derivative
        if self.out_limit is not None:
            out = max(-self.out_limit, min(self.out_limit, out))
        return out
