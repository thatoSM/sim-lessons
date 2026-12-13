// Lesson 7: the Lesson 5 follower node, rewritten in C++. Same topics, same parameters.
#include <chrono>
#include <cmath>
#include <memory>
#include <utility>
#include <vector>

#include "follower_cpp/controller.hpp"
#include "geometry_msgs/msg/twist.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "rclcpp/rclcpp.hpp"

using namespace std::chrono_literals;

class Follower : public rclcpp::Node
{
public:
  Follower()
  : Node("follower")
  {
    // Same parameters as the Python node, so params.yaml works for both
    declare_parameter("kp", 2.0);
    declare_parameter("ki", 0.0);
    declare_parameter("kd", 0.2);
    declare_parameter("max_speed", 0.4);
    declare_parameter("tolerance", 0.1);
    // TODO 1: declare a parameter "max_turn" with default 1.5 (copy one of the lines above).
    //         It will be the biggest turn rate allowed, in radians per second.
    declare_parameter(
      "waypoints", std::vector<double>{2.0, 0.0, 2.0, 2.0, 0.0, 2.0, 0.0, 0.0});

    // The flat list [x1, y1, x2, y2, ...] becomes a list of pairs
    const auto flat = get_parameter("waypoints").as_double_array();
    std::vector<std::pair<double, double>> points;
    for (std::size_t i = 0; i + 1 < flat.size(); i += 2) {
      points.emplace_back(flat[i], flat[i + 1]);
    }
    controller_ = std::make_unique<follower_cpp::WaypointController>(points);

    cmd_pub_ = create_publisher<geometry_msgs::msg::Twist>("cmd_vel", 10);
    odom_sub_ = create_subscription<nav_msgs::msg::Odometry>(
      "odom", 10, [this](nav_msgs::msg::Odometry::ConstSharedPtr msg) {on_odom(*msg);});
    timer_ = create_wall_timer(50ms, [this]() {on_timer();});
  }

private:
  void on_odom(const nav_msgs::msg::Odometry & msg)
  {
    const auto & p = msg.pose.pose.position;
    const auto & q = msg.pose.pose.orientation;
    x_ = p.x;
    y_ = p.y;
    yaw_ = std::atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z));
    have_pose_ = true;
  }

  void on_timer()
  {
    if (!have_pose_) {
      return;  // no odometry yet: is the simulation running?
    }
    // Re-read the gains every tick so `ros2 param set` works while it drives
    auto & pid = controller_->heading_pid;
    pid.kp = get_parameter("kp").as_double();
    pid.ki = get_parameter("ki").as_double();
    pid.kd = get_parameter("kd").as_double();
    controller_->max_speed = get_parameter("max_speed").as_double();
    controller_->tolerance = get_parameter("tolerance").as_double();
    // TODO 2: read "max_turn" the same way as the lines above and store it in pid.out_limit

    const auto cmd = controller_->update(x_, y_, yaw_, 0.05);
    if (cmd.reached) {
      RCLCPP_INFO(
        get_logger(), "reached waypoint %zu of %zu at x=%.2f y=%.2f",
        controller_->index, controller_->waypoints.size(), x_, y_);
    }
    if (controller_->done() && !announced_done_) {
      announced_done_ = true;
      RCLCPP_INFO(get_logger(), "all waypoints done, stopping");
    }
    geometry_msgs::msg::Twist twist;
    twist.linear.x = cmd.speed;
    twist.angular.z = cmd.turn;
    cmd_pub_->publish(twist);  // zeros at the end, which stops the robot
  }

  std::unique_ptr<follower_cpp::WaypointController> controller_;
  rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr cmd_pub_;
  rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr odom_sub_;
  rclcpp::TimerBase::SharedPtr timer_;
  double x_ = 0.0, y_ = 0.0, yaw_ = 0.0;
  bool have_pose_ = false;
  bool announced_done_ = false;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<Follower>());
  rclcpp::shutdown();
  return 0;
}
