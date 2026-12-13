#include <gtest/gtest.h>

#include <cmath>

#include "follower_cpp/controller.hpp"
#include "follower_cpp/pid.hpp"

using follower_cpp::Pid;
using follower_cpp::WaypointController;

TEST(PidTest, ProportionalOnly)
{
  Pid pid(2.0);
  EXPECT_NEAR(pid.update(0.5, 0.1), 1.0, 1e-9);
}

TEST(PidTest, IntegralGrows)
{
  Pid pid(0.0, 1.0);
  pid.update(1.0, 0.1);
  EXPECT_NEAR(pid.update(1.0, 0.1), 0.2, 1e-9);
}

TEST(PidTest, DerivativeReactsToChange)
{
  Pid pid(0.0, 0.0, 1.0);
  pid.update(0.0, 0.1);
  EXPECT_NEAR(pid.update(0.1, 0.1), 1.0, 1e-9);
}

TEST(PidTest, OutputLimit)
{
  Pid pid(10.0, 0.0, 0.0, 1.5);
  EXPECT_DOUBLE_EQ(pid.update(5.0, 0.1), 1.5);
}

TEST(PidTest, AntiWindup)
{
  Pid pid(0.0, 1.0, 0.0, 1.0);
  for (int i = 0; i < 1000; ++i) {
    pid.update(10.0, 0.1);
  }
  EXPECT_LE(std::abs(pid.integral), 1.0);
}

TEST(WaypointTest, VisitsSquareAndFinishes)
{
  WaypointController ctl({{2.0, 0.0}, {2.0, 2.0}, {0.0, 2.0}, {0.0, 0.0}});
  double x = 0.0, y = 0.0, yaw = 0.0;
  const double dt = 0.05;
  for (int i = 0; i < 1200 && !ctl.done(); ++i) {
    const auto cmd = ctl.update(x, y, yaw, dt);
    x += cmd.speed * std::cos(yaw) * dt;
    y += cmd.speed * std::sin(yaw) * dt;
    yaw += cmd.turn * dt;
  }
  EXPECT_TRUE(ctl.done());
  EXPECT_LT(std::hypot(x, y), 0.15);
}

TEST(WaypointTest, WrapAngle)
{
  EXPECT_NEAR(follower_cpp::wrap_angle(2 * M_PI + 0.1), 0.1, 1e-9);
}
