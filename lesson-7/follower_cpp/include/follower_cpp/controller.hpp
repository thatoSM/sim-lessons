// Waypoint following: the same as lesson-5/controller.py.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <utility>
#include <vector>

#include "follower_cpp/pid.hpp"

namespace follower_cpp
{

inline double wrap_angle(double a)
{
  return std::atan2(std::sin(a), std::cos(a));
}

struct Command
{
  double speed = 0.0;  // forward, metres per second
  double turn = 0.0;   // left, radians per second
  bool reached = false;
};

class WaypointController
{
public:
  WaypointController(
    std::vector<std::pair<double, double>> waypoints,
    double kp = 2.0, double ki = 0.0, double kd = 0.2,
    double max_speed = 0.4, double max_turn = 1.5, double tolerance = 0.1)
  : waypoints(std::move(waypoints)),
    max_speed(max_speed), tolerance(tolerance), heading_pid(kp, ki, kd, max_turn) {}

  bool done() const {return index >= waypoints.size();}
  void restart() {index = 0; heading_pid.reset();}

  Command update(double x, double y, double yaw, double dt)
  {
    Command cmd;
    if (done()) {
      return cmd;
    }
    const double dx = waypoints[index].first - x;
    const double dy = waypoints[index].second - y;
    const double distance = std::hypot(dx, dy);
    if (distance < tolerance) {
      ++index;
      heading_pid.reset();
      cmd.reached = true;
      return cmd;
    }
    // Error = how far we must turn to face the waypoint (positive = turn left)
    const double heading_error = wrap_angle(std::atan2(dy, dx) - yaw);
    cmd.turn = heading_pid.update(heading_error, dt);
    // Slow down near the waypoint, and when facing the wrong way
    cmd.speed = std::min(max_speed, distance) * std::max(0.0, std::cos(heading_error));
    return cmd;
  }

  std::vector<std::pair<double, double>> waypoints;
  std::size_t index = 0;
  double max_speed;
  double tolerance;
  Pid heading_pid;
};

}  // namespace follower_cpp
