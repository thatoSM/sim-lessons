"""Lesson 5: drive the Lesson 4 robot through waypoints, using /odom and a PID controller."""
import math

import rclpy
from controller import WaypointController
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node

PERIOD = 0.05  # control loop runs 20 times a second


def yaw_from_quaternion(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


class Follower(Node):
    def __init__(self):
        super().__init__('follower')
        # Parameters like Lesson 3, so `ros2 param set` can tune the PID while it drives
        self.declare_parameter('kp', 2.0)
        self.declare_parameter('ki', 0.0)
        self.declare_parameter('kd', 0.2)
        self.declare_parameter('max_speed', 0.4)
        self.declare_parameter('tolerance', 0.1)
        # A flat list [x1, y1, x2, y2, ...] because parameters cannot hold a list of pairs
        self.declare_parameter('waypoints', [2.0, 0.0, 2.0, 2.0, 0.0, 2.0, 0.0, 0.0])

        flat = self.get_parameter('waypoints').value
        points = list(zip(flat[0::2], flat[1::2]))
        self.ctl = WaypointController(points)
        self.pose = None
        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.create_subscription(Odometry, 'odom', self.on_odom, 10)
        self.create_timer(PERIOD, self.on_timer)
        self.announced_done = False

    def on_odom(self, msg):
        p = msg.pose.pose.position
        self.pose = (p.x, p.y, yaw_from_quaternion(msg.pose.pose.orientation))

    def on_timer(self):
        if self.pose is None:
            return  # no odometry yet: is the simulation running?
        # Re-read the gains every tick so live changes take effect
        pid = self.ctl.heading_pid
        pid.kp = self.get_parameter('kp').value
        pid.ki = self.get_parameter('ki').value
        pid.kd = self.get_parameter('kd').value
        self.ctl.max_speed = self.get_parameter('max_speed').value
        self.ctl.tolerance = self.get_parameter('tolerance').value

        x, y, yaw = self.pose
        speed, turn, reached = self.ctl.update(x, y, yaw, PERIOD)
        if reached:
            self.get_logger().info(
                f'reached waypoint {self.ctl.index} of {len(self.ctl.waypoints)} at x={x:.2f} y={y:.2f}')
        if self.ctl.done and not self.announced_done:
            self.announced_done = True
            self.get_logger().info('all waypoints done, stopping')
        cmd = Twist()
        cmd.linear.x = speed
        cmd.angular.z = turn
        self.cmd_pub.publish(cmd)  # also publishes zeros at the end, which stops the robot


def main():
    rclpy.init()
    node = Follower()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
