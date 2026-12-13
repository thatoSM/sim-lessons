// Times the control step. Run it, then run `python3 bench.py` and compare.
// The loop is the same in both: drive a pretend robot around a square, over and over.
#include <chrono>
#include <cmath>
#include <cstdio>

#include "follower_cpp/controller.hpp"

int main(int argc, char ** argv)
{
  const long steps = argc > 1 ? std::atol(argv[1]) : 2000000;
  follower_cpp::WaypointController ctl({{2.0, 0.0}, {2.0, 2.0}, {0.0, 2.0}, {0.0, 0.0}});
  double x = 0.0, y = 0.0, yaw = 0.0, checksum = 0.0;
  const double dt = 0.05;

  const auto start = std::chrono::steady_clock::now();
  for (long i = 0; i < steps; ++i) {
    if (ctl.done()) {
      ctl.restart();
    }
    const auto cmd = ctl.update(x, y, yaw, dt);
    x += cmd.speed * std::cos(yaw) * dt;
    y += cmd.speed * std::sin(yaw) * dt;
    yaw += cmd.turn * dt;
    checksum += x + y;  // WHY: the compiler may delete work whose result is never used
  }
  const auto elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
  std::printf("C++:    %.3f microseconds per control step (%ld steps, checksum %.1f)\n",
    elapsed / static_cast<double>(steps) * 1e6, steps, checksum);
  return 0;
}
