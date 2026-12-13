// A PID controller: the same as lesson-5/pid.py, line for line.
#pragma once

#include <algorithm>
#include <cmath>
#include <optional>

namespace follower_cpp
{

class Pid
{
public:
  // out_limit < 0 means "no limit" (C++ has no None, so we use a sentinel)
  explicit Pid(double kp, double ki = 0.0, double kd = 0.0, double out_limit = -1.0)
  : kp(kp), ki(ki), kd(kd), out_limit(out_limit) {}

  void reset()
  {
    integral = 0.0;
    prev_error_.reset();
  }

  double update(double error, double dt)
  {
    if (dt <= 0.0) {
      return 0.0;
    }
    integral += error * dt;
    if (out_limit >= 0.0 && ki != 0.0) {
      // Anti-windup: stop the integral growing forever when the robot is stuck
      const double limit = out_limit / std::abs(ki);
      integral = std::clamp(integral, -limit, limit);
    }
    // First call has no previous error, so there is no derivative yet
    const double derivative = prev_error_ ? (error - *prev_error_) / dt : 0.0;
    prev_error_ = error;
    double out = kp * error + ki * integral + kd * derivative;
    if (out_limit >= 0.0) {
      out = std::clamp(out, -out_limit, out_limit);
    }
    return out;
  }

  // Public on purpose (like the Python version) so the node can change gains while running
  double kp;
  double ki;
  double kd;
  double out_limit;
  double integral = 0.0;

private:
  std::optional<double> prev_error_;
};

}  // namespace follower_cpp
