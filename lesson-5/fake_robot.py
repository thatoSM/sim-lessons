"""Lesson 5: a pretend robot that speaks ROS (no Gazebo). It listens to /cmd_vel and publishes /odom.

Handy when Gazebo is slow or broken, and CI uses it to test the follower with real ROS.
"""
import math

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node

DT = 0.02  # 50 updates a second, like the real DiffDrive odometry


class FakeRobot(Node):
    def __init__(self):
        super().__init__('fake_robot')
        self.x = self.y = self.yaw = 0.0
        self.v = self.w = 0.0
        self.create_subscription(Twist, 'cmd_vel', self.on_cmd, 10)
        self.odom_pub = self.create_publisher(Odometry, 'odom', 10)
        self.create_timer(DT, self.on_timer)

    def on_cmd(self, msg):
        self.v = msg.linear.x
        self.w = msg.angular.z

    def on_timer(self):
        self.x += self.v * math.cos(self.yaw) * DT
        self.y += self.v * math.sin(self.yaw) * DT
        self.yaw += self.w * DT
        odom = Odometry()
        odom.header.stamp = self.get_clock().now().to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_footprint'
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.orientation.z = math.sin(self.yaw / 2.0)
        odom.pose.pose.orientation.w = math.cos(self.yaw / 2.0)
        self.odom_pub.publish(odom)


def main():
    rclpy.init()
    node = FakeRobot()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
